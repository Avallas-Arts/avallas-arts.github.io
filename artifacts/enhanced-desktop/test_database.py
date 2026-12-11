"""
Author: Sara Taylor
Course: CS-499 Capstone
Description: Automated unit tests for the MongoDB database manager.
Proves schema validation, CRUD operations, offline state tracking, and security.
"""

import unittest
from database_manager import DatabaseManager
from pymongo.errors import WriteError
import uuid

class TestDatabaseManager(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """
        Sets up a connection to a specific test database before tests run.
        Ensures tests don't modify the actual database.
        """
        # Connect to a dedicated test database
        cls.db_manager = DatabaseManager( connection_string = "mongodb://localhost:27017/")
        # Override the db to point to a test instance
        cls.db_manager.db = cls.db_manager.client["avallas_inventory_TEST"]
        # Force the schema setup on the test database
        cls.db_manager._setup_inventory_collection()

    def setUp(self):
        """
        Clears the test collections before every individual test run.
        Ensures a clean state for reliable testing.
        """
        self.db_manager.db.inventory_items.delete_many({})
        self.db_manager.db.users.delete_many({})



    """
    TESTS
    """

    def test_schema_validation_enforcement(self):
        """
        TEST 1:
        Prove the NoSQL schema validation works.
        Attempts to insert an item with an invalid string quantity instead of an integer.
        """
        invalid_document = {
            "sync_id" : str(uuid.uuid4()),
            "item_name" : "Test Item",
            "quantity" : "five", # INVALID: Should be an integer
            "description" : "A test item.",
            "last_modified" : 123456789.0,
            "is_deleted" : False,
            "is_dirty" : True
        }

        # A WriteError is expected because the schema requires an integer.
        with self.assertRaises(WriteError):
            self.db_manager.db.inventory_items.insert_one(invalid_document)

    def test_crud_and_soft_delete(self):
        """
        TEST 2:
        Proves CRUD operations and the soft delete logic.
        """
        test_sync_id = str(uuid.uuid4())

        # Create an item
        self.db_manager.add_item(test_sync_id, "Test", 10, "A test")

        # Read active items
        active_items = self.db_manager.get_active_items()
        self.assertEqual(len(active_items), 1)
        self.assertEqual(active_items[0]["item_name"], "Test")

        # Soft delete the item.
        self.db_manager.soft_delete_item(test_sync_id)

        # Read active items again. Should find 0 if successful soft delete.
        active_items_after_delete = self.db_manager.get_active_items()
        self.assertEqual(len(active_items_after_delete), 0)

        # Verify the tombstone still exists
        raw_document = self.db_manager.db.inventory_items.find_one({ "sync_id" : test_sync_id })
        self.assertTrue(raw_document["is_deleted"])
        self.assertTrue(raw_document["is_dirty"])

    def test_offline_state_tracking(self):
        """
        TEST 3:
        Proves the database tracks dirty records created/edited offline.
        """
        id_1 = str(uuid.uuid4())
        id_2 = str(uuid.uuid4())

        # Add two items, flagged dirty by default
        self.db_manager.add_item( id_1, "Item 1", 5, "Description 1" )
        self.db_manager.add_item( id_2, "Item 2", 10, "Description 2" )

        # Mark item 1 successfully synced.
        self.db_manager.mark_items_synced([id_1])

        # Get unsynced changes. Should only return item 2.
        unsynced = self.db_manager.get_unsynced_changes()
        self.assertEqual(len(unsynced), 1)
        self.assertEqual(unsynced[0]["sync_id"], id_2)

    def test_user_registration_and_authentication(self):
        """
        TEST 4:
        Proves password hashing and secure login.
        """
        # Register a new user.
        self.assertTrue(self.db_manager.register_user( "testUser", "securePassword123" ))

        # Attempt to register the same username. Should fail.
        self.assertFalse(self.db_manager.register_user( "testUser", "anotherPassword123" ))

        # Verify successful login with correct password.
        self.assertTrue(self.db_manager.verify_user( "testUser", "securePassword123" ))

        # Verify failed login with incorrect password. Should fail.
        self.assertFalse(self.db_manager.verify_user( "testUser", "wrongPassword" ))

        # Verify the database is not storing the password in plain text.
        raw_user = self.db_manager.db.users.find_one({ "username" : "testUser" })
        self.assertNotEqual(raw_user["password"], "securePassword123")

    @classmethod
    def tearDownClass(cls):
        """
        Cleans up and drops the test database after all tests are finished.
        """
        cls.db_manager.client.drop_database("avallas_inventory_TEST")
        cls.db_manager.client.close()


if __name__ == '__main__':
    unittest.main()
