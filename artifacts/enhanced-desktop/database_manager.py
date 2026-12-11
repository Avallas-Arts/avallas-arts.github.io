"""
Author: Sara Taylor
Course: CS-499 Capstone
Description: MongoDB database manager for the Avalla's Inventory System desktop backend.
Implements schema validation, offline-first sync tracking, and secure password hashing.
"""

import pymongo
from pymongo.errors import CollectionInvalid
import bcrypt
from datetime import datetime, timezone
import os

class DatabaseManager:
    def __init__(self, connection_string = None):
        """
        Initializes the MongoDB connection and configures the database.
        """
        connection_string = connection_string or os.getenv("AVALLA_MONGO_URI", "mongodb://localhost:27017/")
        
        # Connect to the local MongoDB server, adding a 3 second timeout for failed connection
        self.client = pymongo.MongoClient(connection_string, serverSelectionTimeoutMS = 3000)
        self.db = self.client["avallas_inventory"]

        # Enforce schemas and indexes upon initialization
        self._setup_inventory_collection()

    def _setup_inventory_collection(self):
        """
        Manages NoSQL trade-offs by enforcing a $jsonSchema.
        Ensures data integrity matches the Android SQLite structure.
        """
        # Define the exact data types and required fields for inventory docs
        inventory_schema = {
            "$jsonSchema" : {
                "bsonType" : "object",
                "required" : ["sync_id", "item_name", "quantity", "last_modified", "is_deleted", "is_dirty"],
                "properties" : {
                    "sync_id" : {
                        "bsonType" : "string",
                        "description" : "UUIDv4 string to prevent ID collisions during offline sync."
                    },
                    "item_name" : {
                        "bsonType" : "string"
                    },
                    "quantity" : {
                        "bsonType" : "int",
                        "minimum" : 0,
                        "description" : "Quantity must be an integer of 0 or greater."
                    },
                    "description" : {
                        "bsonType" : "string",
                    },
                    "last_modified" : {
                        "bsonType" : "double",
                        "description" : "Unix timestamp for last-write-wins conflict resolution."
                    },
                    "is_deleted" : {
                        "bsonType" : "bool",
                        "description" : "Tombstone flag for soft deletes."
                    },
                    "is_dirty" : {
                        "bsonType" : "bool",
                        "description" : "Flag to mark records that were edited offline waiting for sync."
                    }
                }
            }
        }

        # Attempt to create the collection with the validation schema
        try:
            self.db.create_collection("inventory_items", validator = inventory_schema)
        except CollectionInvalid:
            # If the collection already exists, apply the schema modification to it.
            self.db.command("collMod", "inventory_items", validator = inventory_schema)

        # Create a unique index on sync_id for O(1) database lookups
        # Prevents duplicate documents
        self.db.inventory_items.create_index("sync_id", unique = True)



    """
    USER REGISTRATION / AUTHENTICATION
    """

    def register_user(self, username, password):
        """
        Registers a new desktop user with a securely hashed password.
        Removes the flaw of storing plain-text passwords.
        """
        # Check if the username already exists
        if self.db.users.find_one({ "username" : username }):
            return False

        # Generate a secure salt and hash the password using bcrypt
        # .encode('utf-8') converts Python string into bytes for bcrypt
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

        # Store the username and hashed password (decoded into string for MongoDB)
        user_document = {
            "username" : username,
            "password" : hashed_password.decode('utf-8')
        }

        self.db.users.insert_one(user_document)
        return True

    def verify_user(self, username, password):
        """
        Verifies user credentials during desktop login.
        Uses bcrypt.checkpw to safely compare incoming pass / stored pass
        """
        # Retrieve the user document from MongoDB
        user = self.db.users.find_one({ "username" : username })

        if not user:
            return False

        # Retrieve the stored hash, convert both stored / typed pass to bytes
        stored_hash = user["password"].encode('utf-8')
        typed_password = password.encode('utf-8')

        # bcrypt.checkpw automatically extracts the salt from the stored hash
        # and checks if the typed_password matches
        if bcrypt.checkpw(typed_password, stored_hash):
            return True

        return False



    """
    INVENTORY CRUD METHODS (OFFLINE-FIRST ARCHITECTURE)
    """

    def add_item(self, sync_id, item_name, quantity, description, last_modified = None):
        """
        Creates a new inventory item.
        If created locally on desktop, generates a UTC timestamp.
        Marks the item as dirty so the sync bridge knows to push it to the mobile database.
        """
        if last_modified is None:
            # Uses UTC timestamp in milliseconds to match mobile database
            last_modified = datetime.now(timezone.utc).timestamp() * 1000

        item_document = {
            "sync_id" : sync_id,
            "item_name" : item_name,
            "quantity" : quantity,
            "description" : description,
            "last_modified" : float(last_modified),
            "is_deleted" : False,
            "is_dirty" : True
        }

        self.db.inventory_items.insert_one(item_document)
        return True

    def get_active_items(self):
        """
        Retrieves only active items for the Tkinter UI dashboard.
        Filters out soft-deleted (tombstone) items.
        """
        # Query MongoDB for items where is_deleted is exactly False
        cursor = self.db.inventory_items.find({ "is_deleted" : False })

        # Convert the PyMongo cursor into a Python list of dictionaries
        return list(cursor)

    def update_item_quantity(self, sync_id, new_quantity):
        """
        Updates the quantity, refreshes the timestamp, flags item as dirty for sync.
        """
        new_timestamp = datetime.now(timezone.utc).timestamp() * 1000

        update_query = {
            "$set" : {
                "quantity" : new_quantity,
                "last_modified" : float(new_timestamp),
                "is_dirty" : True
            }
        }

        # Query by sync_id instead of the default MongoDB _id
        result = self.db.inventory_items.update_one({ "sync_id" : sync_id }, update_query )
        return result.modified_count > 0

    def soft_delete_item(self, sync_id):
        """
        Performs a soft delete (tombstone).
        Instead of destroying the record, it flags it as deleted / dirty.
        During the next sync, the Android database will delete the record.
        """
        new_timestamp = datetime.now(timezone.utc).timestamp() * 1000

        update_query = {
            "$set" : {
                "is_deleted" : True,
                "is_dirty" : True,
                "last_modified" : float(new_timestamp)
            }
        }

        result = self.db.inventory_items.update_one({ "sync_id" : sync_id}, update_query )
        return result.modified_count > 0



    """
    SYNC BRIDGE HELPER METHODS
    """
    def get_unsynced_changes(self):
        """
        Retrieves all records that were created, updated, or soft-deleted
        offline (is_dirty is True).
        These will be packaged into a JSON payload and sent to the Android device.
        """
        # Exclude the MongoDB-specific '_id' fields from the results for translation
        # using "_id" : 0 to tell MongoDB not to return the internal objectID.
        cursor = self.db.inventory_items.find({ "is_dirty" : True}, {"_id" : 0 })
        return list(cursor)

    def mark_items_synced(self, sync_ids):
        """
        Once the sync is complete and successful, this method resets
        is_dirty flag to False for the specific items.
        """
        if not sync_ids:
            return True

        update_query = {
            "$set" : {
                "is_dirty" : False
            }
        }

        # Update all documents where the sync_id is in the provided list
        result = self.db.inventory_items.update_many({ "sync_id" : { "$in" : sync_ids } }, update_query)
        return result.modified_count > 0


    def get_all_items_for_sync(self):
        """
        Retrieves every inventory record, including soft-delete
        tombstones, excluding MongoDB's internal _id field.
        Used by SyncEngine to build an O(1) lookup
        dictionary during sync.
        """
        cursor = self.db.inventory_items.find({}, {"_id": 0})
        return list(cursor)

    def upsert_synced_item(self, item_data):
        """
        Inserts a new item or updates an existing item from a remote sync.
        Explicitly sets is_dirty to False so the synced record does
        not create an infinite loop.
        """
        clean_document = {
            "sync_id": str(item_data["sync_id"]),
            "item_name": str(item_data["item_name"]),
            "quantity": int(item_data["quantity"]),
            "description": str(item_data.get("description", "")),
            "last_modified": float(item_data["last_modified"]),
            "is_deleted": bool(item_data["is_deleted"]),
            "is_dirty": False
        }

        result = self.db.inventory_items.update_one(
            {"sync_id": clean_document["sync_id"]},
            {"$set": clean_document},
            upsert = True
        )
        return result.acknowledged

    