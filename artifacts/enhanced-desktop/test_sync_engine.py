"""
Author: Sara Taylor
Course: CS-499 Capstone
Description: Automated unittest for SyncEngine. Verifies O(N + M) reconciliation,
Last-Write-Wins conflict resolution, tombstone propagation, tie-breaking,
and fail-fast payload validation using an in-memory mock database.
"""

import unittest
from sync_engine import SyncEngine


class MockDatabaseManager:
    """
    In-memory stand in for DatabaseManager to isolate SyncEngine logic
    during all automated unit testing.
    """

    def __init__(self, initial_items = None):
        self.store = {}
        if initial_items:
            for item in initial_items:
                self.store[item["sync_id"]] = dict(item)


    def get_all_items_for_sync(self):
        return [dict(item) for item in self.store.values()]

    def upsert_synced_item(self, item_data):
        clean_doc = {
            "sync_id": str(item_data["sync_id"]),
            "item_name": str(item_data["item_name"]),
            "quantity": int(item_data["quantity"]),
            "description": str(item_data.get("description", "")),
            "last_modified": float(item_data["last_modified"]),
            "is_deleted": bool(item_data["is_deleted"]),
            "is_dirty": False
        }
        self.store[clean_doc["sync_id"]] = clean_doc
        return True

    def mark_items_synced(self, sync_ids):
        for sync_id in sync_ids:
            if sync_id in self.store:
                self.store[sync_id]["is_dirty"] = False
        return True


# Helper to build consistent test inventory records.
def make_item(
    sync_id,
    item_name = "Sticker Pack",
    quantity = 10,
    description = "Vinyl stickers",
    last_modified = 1700000000000.0,
    is_deleted = False,
    is_dirty = True
    ):
        return {
            "sync_id": sync_id,
            "item_name": item_name,
            "quantity": quantity,
            "description": description,
            "last_modified": last_modified,
            "is_deleted": is_deleted,
            "is_dirty": is_dirty
        }


class TestSyncEngine(unittest.TestCase):
    """
    Unit tests covering algorithmic and security cases in SyncEngine.
    """

    def test_mobile_only_item_inserted_to_desktop(self):
        # A new mobile item should be inserted into desktop with is_dirty = False
        mock_db = MockDatabaseManager()
        engine = SyncEngine(mock_db)

        incoming = [make_item("uuid-1", item_name = "Art Print", quantity = 5)]
        result = engine.reconcile(incoming)

        self.assertEqual(result["stats"]["inserted_to_desktop"], 1)
        self.assertEqual(len(result["outgoing_items"]), 0)
        self.assertIn("uuid-1", mock_db.store)
        self.assertFalse(mock_db.store["uuid-1"]["is_dirty"])

    def test_desktop_only_item_pushed_to_mobile(self):
        # A desktop-only item should be returned in outgoing_items and marked clean.
        desktop_item = make_item("uuid-2", item_name = "Coloring Book", quantity = 12, is_dirty = True)
        mock_db = MockDatabaseManager([desktop_item])
        engine = SyncEngine(mock_db)

        result = engine.reconcile([])

        self.assertEqual(result["stats"]["pushed_to_mobile"], 1)
        self.assertEqual(len(result["outgoing_items"]), 1)
        self.assertEqual(result["outgoing_items"][0]["sync_id"], "uuid-2")
        self.assertFalse(mock_db.store["uuid-2"]["is_dirty"])

    def test_lww_newer_mobile_edit_wins(self):
        # When both devices edit the same item, the newer mobile timestamp overwrites desktop.
        desktop_item = make_item("uuid-3", quantity = 10, last_modified = 1000.0)
        mobile_item = make_item("uuid-3", quantity = 4, last_modified = 2000.0)

        mock_db = MockDatabaseManager([desktop_item])
        engine = SyncEngine(mock_db)

        result = engine.reconcile([mobile_item])

        self.assertEqual(result["stats"]["updated_on_desktop"], 1)
        self.assertEqual(result["stats"]["conflicts_resolved"], 1)
        self.assertEqual(mock_db.store["uuid-3"]["quantity"], 4)
        self.assertFalse(mock_db.store["uuid-3"]["is_dirty"])
        self.assertEqual(len(result["outgoing_items"]), 0)

    def test_lww_newer_desktop_edit_wins(self):
        # When desktop has a newer timestamp, desktop state is pushed back to mobile.
        desktop_item = make_item("uuid-4", quantity = 25, last_modified = 5000.0, is_dirty = True)
        mobile_item = make_item("uuid-4", quantity = 18, last_modified = 3000.0)

        mock_db = MockDatabaseManager([desktop_item])
        engine = SyncEngine(mock_db)

        result = engine.reconcile([mobile_item])

        self.assertEqual(result["stats"]["pushed_to_mobile"], 1)
        self.assertEqual(result["stats"]["conflicts_resolved"], 1)
        self.assertEqual(mock_db.store["uuid-4"]["quantity"], 25)
        self.assertFalse(mock_db.store["uuid-4"]["is_dirty"])
        self.assertEqual(result["outgoing_items"][0]["quantity"], 25)

    def test_tie_breaker_tombstone_wins_over_active_edit(self):
        # On an exact timestamp tie, a soft-delete tombstone overrides an active edit.
        desktop_item = make_item("uuid-5", quantity = 8, last_modified = 4000.0, is_deleted = False)
        mobile_tombstone = make_item("uuid-5", quantity = 8, last_modified = 4000.0, is_deleted = True)

        mock_db = MockDatabaseManager([desktop_item])
        engine = SyncEngine(mock_db)

        result = engine.reconcile([mobile_tombstone])

        self.assertEqual(result["stats"]["updated_on_desktop"], 1)
        self.assertEqual(result["stats"]["conflicts_resolved"], 1)
        self.assertTrue(mock_db.store["uuid-5"]["is_deleted"])

    def test_tie_breaker_desktop_wins_when_both_active(self):
        # On an exact timestamp tie between two active edits, desktop acts as authority.
        desktop_item = make_item("uuid-6", quantity = 15, last_modified = 4000.0, is_deleted = False)
        mobile_item = make_item("uuid-6", quantity = 7, last_modified = 4000.0, is_deleted = False)

        mock_db = MockDatabaseManager([desktop_item])
        engine = SyncEngine(mock_db)

        result = engine.reconcile([mobile_item])

        self.assertEqual(result["stats"]["pushed_to_mobile"], 1)
        self.assertEqual(result["stats"]["conflicts_resolved"], 1)
        self.assertEqual(mock_db.store["uuid-6"]["quantity"], 15)
        self.assertEqual(result["outgoing_items"][0]["quantity"], 15)

    def test_idempotency_identical_records_skipped(self):
        # Syncing identical records with matching timestamps performs zero unnecessary writes.
        desktop_item = make_item("uuid-7", quantity = 9, last_modified = 6000.0, is_dirty = False)
        mobile_item = make_item("uuid-7", quantity = 9, last_modified = 6000.0)

        mock_db = MockDatabaseManager([desktop_item])
        engine = SyncEngine(mock_db)

        result = engine.reconcile([mobile_item])

        self.assertEqual(result["stats"]["skipped_identical"], 1)
        self.assertEqual(result["stats"]["updated_on_desktop"], 0)
        self.assertEqual(result["stats"]["pushed_to_mobile"], 0)
        self.assertEqual(len(result["outgoing_items"]), 0)

    def test_validation_rejects_malformed_batch_without_mutating_db(self):
        # A single invalid record in a batch must fail fast before any DB writes occur. 
        mock_db = MockDatabaseManager()
        engine = SyncEngine(mock_db)

        valid_item = make_item("uuid-valid", quantity = 3)
        bad_negative_qty = make_item("uuid-bad", quantity = -5)

        with self.assertRaises(ValueError):
            engine.reconcile([valid_item, bad_negative_qty])

        # Confirm fail-fast behavior: even the valid item was not written
        self.assertEqual(len(mock_db.store), 0)

    def test_validation_rejects_boolean_quantity_and_bad_types(self):
        # Explicitly rejects Python booleans masquerading as ints and non-list payloads.
        mock_db = MockDatabaseManager()
        engine = SyncEngine(mock_db)

        bool_qty_item = make_item("uuid-bool", quantity = True)
        with self.assertRaises(ValueError):
            engine.reconcile([bool_qty_item])

        with self.assertRaises(ValueError):
            engine.reconcile({"not": "a list"})


if __name__ == "__main__":
    unittest.main(verbosity = 2)