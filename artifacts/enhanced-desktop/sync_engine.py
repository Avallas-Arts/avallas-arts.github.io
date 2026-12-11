"""
Author: Sara Taylor
Course: CS-499 Capstone
Description: Offline-first sync and Last-Write-Wins conflict resolution engine.
Uses hash-map indexing for O(N+M) reconciliation, deterministic tie-breaking, 
tombstone propagation, and defensive payload validation.
"""

class SyncEngine:
    """
    Reconciles an incoming batch of mobile inventory records against the
    desktop MongoDB collection using Last-Write-Wins conflict resolution.
    """

    REQUIRED_FIELDS = (
        "sync_id",
        "item_name",
        "quantity",
        "last_modified",
        "is_deleted"
    )

    def __init__(self, db_manager):
        """
        Receives DatabaseManager with dependency injection to keep algorithmic
        logic decoupled from database connection details.
        """
        self.db_manager = db_manager

    def _validate_record(self, record):
        """
        Validates an incoming sync record before processing.
        Defends against corrupt or harmful payloads.
        Raises ValueError if any field violates schema constraints.
        """
        if not isinstance(record, dict):
            raise ValueError("Each sync record must be a JSON object.")

        for field in self.REQUIRED_FIELDS:
            if field not in record:
                raise ValueError(f"Missing required field: '{field}'")

        sync_id = record["sync_id"]
        if not isinstance(sync_id, str) or not sync_id.strip():
            raise ValueError("'sync_id' must be a non-empty string.")

        item_name = record["item_name"]
        if not isinstance(item_name, str) or not item_name.strip():
            raise ValueError("'item_name' must be a non-empty string.")

        # Explicitly reject booleans. isinstance(True, int) is True in Python.
        quantity = record["quantity"]
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
            raise ValueError("'quantity' must be a non-negative integer.")

        last_modified = record["last_modified"]
        if isinstance(last_modified, bool) or not isinstance(last_modified, (int, float)) or last_modified < 0:
            raise ValueError("'last_modified' must be a non-negative Unix timestamp.")

        if not isinstance(record["is_deleted"], bool):
            raise ValueError("'is_deleted' must be a boolean.")

        description = record.get("description", "")
        if not isinstance(description, str):
            raise ValueError("'description' must be a string.")

    def _records_match(self, local_item, remote_item):
        """
        Check if the two records have an identical inventory state.
        Compares fields so unchanged records are skipped.
        """
        return (
            local_item.get("item_name") == remote_item.get("item_name")
            and int(local_item.get("quantity", 0)) == int(remote_item.get("quantity", 0))
            and local_item.get("description", "") == remote_item.get("description", "")
            and bool(local_item.get("is_deleted", False)) == bool(remote_item.get("is_deleted", False))
        )

    def _format_outgoing(self, item):
        """
        Returns a clean JSON-serializable dictionary for the mobile client.
        """
        return {
            "sync_id": str(item["sync_id"]),
            "item_name": str(item["item_name"]),
            "quantity": int(item["quantity"]),
            "description": str(item.get("description", "")),
            "last_modified": float(item["last_modified"]),
            "is_deleted": bool(item["is_deleted"])
        }

    def reconcile(self, incoming_items):
        """
        Reconciles incoming mobile records against all desktop MongoDB records.
        
        Complexity: N = number of desktop records, M = number of mobile records. 
        Time complexity is O(N + M) via hash-map indexing using sync_id.
        Space complexity is O(N + M) for desktop lookup dictionary and output payload.
        
        Returns a dict containing:
        'outgoing_items': list of records the mobile device should upsert.
        'stats': summary count of sync actions taken
        """
        if not isinstance(incoming_items, list):
            raise ValueError("Sync payload must be a list of inventory records.")

        # Validate the entire incoming batch before interacting with database state.
        for record in incoming_items:
            self._validate_record(record)

        # Build O(1) lookup hash map of all desktop records + tombstones
        desktop_items = self.db_manager.get_all_items_for_sync()
        desktop_map = {item["sync_id"]: item for item in desktop_items}

        seen_sync_ids = set()
        outgoing_items = []
        synced_desktop_ids = []

        # Keep track of all updates to ensure successful sync.
        stats = {
            "inserted_to_desktop": 0,
            "updated_on_desktop": 0,
            "pushed_to_mobile": 0,
            "conflicts_resolved": 0,
            "skipped_identical": 0
        }

        # PASS 1:
        # Process incoming mobile records against the desktop hash map. O(M)
        for remote_item in incoming_items:
            sync_id = remote_item["sync_id"]
            seen_sync_ids.add(sync_id)

            # CASE 1:
            # Record exists on mobile only -> Insert into desktop MongoDB
            if sync_id not in desktop_map:
                self.db_manager.upsert_synced_item(remote_item)
                stats["inserted_to_desktop"] += 1
                continue

            # CASE 2:
            # Record exists on both devices -> Resolve with timestamps.
            local_item = desktop_map[sync_id]
            local_ts = float(local_item["last_modified"])
            remote_ts = float(remote_item["last_modified"])

            if remote_ts > local_ts:
                # Mobile edit is newer -> overwrite desktop record
                self.db_manager.upsert_synced_item(remote_item)
                stats["updated_on_desktop"] += 1
                stats["conflicts_resolved"] += 1

            elif local_ts > remote_ts:
                # Desktop edit is newer -> send desktop record to mobile
                outgoing_items.append(self._format_outgoing(local_item))
                synced_desktop_ids.append(sync_id)
                stats["pushed_to_mobile"] += 1
                stats["conflicts_resolved"] += 1

            else:
                # Timestamp tie. Check for identical state.
                if self._records_match(local_item, remote_item):
                    if local_item.get("is_dirty", False):
                        synced_desktop_ids.append(sync_id)
                    stats["skipped_identical"] += 1
                else:
                    # Deterministic tie-breaker:
                    # 1. Tombstone priority: soft delete wins over active edit to prevent zombie items.
                    # 2. Otherwise, desktop hub acts as the deterministic authority.
                    remote_deleted = bool(remote_item["is_deleted"])
                    local_deleted = bool(local_item["is_deleted"])

                    if remote_deleted and not local_deleted:
                        self.db_manager.upsert_synced_item(remote_item)
                        stats["updated_on_desktop"] += 1
                    else:
                        outgoing_items.append(self._format_outgoing(local_item))
                        synced_desktop_ids.append(sync_id)
                        stats["pushed_to_mobile"] += 1

                    stats["conflicts_resolved"] += 1

        # PASS 2:
        # Push desktop only records to mobile. O(N)
        for sync_id, local_item in desktop_map.items():
            if sync_id not in seen_sync_ids:
                outgoing_items.append(self._format_outgoing(local_item))
                if local_item.get("is_dirty", False):
                    synced_desktop_ids.append(sync_id)
                stats["pushed_to_mobile"] += 1

        # Clear is_dirty flags on desktop records that have been reconciled.
        if synced_desktop_ids:
            self.db_manager.mark_items_synced(synced_desktop_ids)

        return {
            "outgoing_items": outgoing_items,
            "stats": stats
        }
    