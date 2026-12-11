/*
 * Author: Sara Taylor
 * Course: CS-499 Capstone (Originally CS-360)
 */

package com.zybooks.inventoryapp;

/*
 *  This code establishes the SQLite database shell,
 *  defines the two required tables (users & inventory),
 *  and sets up the creation / upgrade logic.
 *
 *  The code has been enhanced to improve functionality and
 *  create compatibility with the desktop application's database.
 *  It has also been enhanced to allow local sync with the
 *  desktop database.
*/

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import java.util.UUID;

import java.security.MessageDigest;
import java.security.SecureRandom;

import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONObject;


/**
 * InventoryDatabaseHelper manages database creation and version management.
 * Extending SQLiteOpenHelper provides a shell for local SQLite database ops.
 */
public class InventoryDatabaseHelper extends SQLiteOpenHelper {
    // Define the database name and version.
    // ENHANCEMENT: Incrementing the version number to 2 triggers onUpgrade,
    // which will drop the old tables and rebuild them with the new sync-ready schema.
    private static final String DATABASE_NAME = "inventory_app.db";
    private static final int DATABASE_VERSION = 2;

    // **********
    // Table: USERS
    // **********
    // Define the table name and column names for the users table
    public static final String TABLE_USERS = "users";
    public static final String COLUMN_USER_ID = "_id";
    public static final String COLUMN_USERNAME = "username";
    public static final String COLUMN_PASSWORD = "password";

    // **********
    // Table: INVENTORY
    // **********
    // Define the table name and column names for the inventory table.
    public static final String TABLE_INVENTORY = "inventory";

    // Original local Android identifier
    public static final String COLUMN_ITEM_ID = "_id";

    // ENHANCEMENT: sync_id uses UUIDv4 to prevent primary key collisions
    // when merging offline data with the MongoDB desktop app.
    public static final String COLUMN_SYNC_ID = "sync_id";

    public static final String COLUMN_ITEM_NAME = "item_name";
    public static final String COLUMN_ITEM_QUANTITY = "quantity";
    public static final String COLUMN_ITEM_DESCRIPTION = "description";

    // ENHANCEMENT: Offline-first state tracking columns.
    // SQLite lacks native DATETIME or BOOLEAN types.
    // last_modified uses INTEGER for Last-Write-Wins conflict resolution
    public static final String COLUMN_LAST_MODIFIED = "last_modified";

    // is_deleted uses INTEGER (0 = false, 1 = true) to flag items like a tombstone,
    // preventing deleted items from returning during sync.
    public static final String COLUMN_IS_DELETED = "is_deleted";

    // is_dirty uses INTEGER (0 = false, 1 = true) to flag records that
    // have been edited offline and are waiting to be pushed to the desktop backend.
    public static final String COLUMN_IS_DIRTY = "is_dirty";


    // **********
    // SQL Creation Strings
    // **********
    // Construct the SQL statement to create the users table.
    private static final String CREATE_TABLE_USERS =
            "CREATE TABLE " + TABLE_USERS + " (" +
                    COLUMN_USER_ID + " INTEGER PRIMARY KEY AUTOINCREMENT, " +
                    COLUMN_USERNAME + " TEXT UNIQUE, " + // UNIQUE prevents duplicate usernames
                    COLUMN_PASSWORD + " TEXT)";

    // Construct the SQL statement to create the inventory table
    // ENHANCEMENT: Updated creation string integrates the distributed system columns.
    // DEFAULT constraints are used so local edits automatically flag themselves as dirty.
    private static final String CREATE_TABLE_INVENTORY =
            "CREATE TABLE " + TABLE_INVENTORY + " (" +
                    COLUMN_ITEM_ID + " INTEGER PRIMARY KEY AUTOINCREMENT, " +
                    COLUMN_SYNC_ID + " TEXT UNIQUE, " +
                    COLUMN_ITEM_NAME + " TEXT, " +
                    COLUMN_ITEM_QUANTITY + " INTEGER, " +
                    COLUMN_ITEM_DESCRIPTION + " TEXT, " +
                    COLUMN_LAST_MODIFIED + " INTEGER, " +
                    COLUMN_IS_DELETED + " INTEGER DEFAULT 0, " +
                    COLUMN_IS_DIRTY + " INTEGER DEFAULT 1)";


    /**
      Constructor for the database helper.
      @param context: The context of the activity calling this helper
     */
    public InventoryDatabaseHelper(Context context) {
        // Pass the database name and version to the superclass
        // null is passed for the CursorFactory, using the default
        super(context, DATABASE_NAME, null, DATABASE_VERSION);
    }

    /**
     * This is called when the database is created for the first time.
     * This is where execution of the table creation SQL statement occurs.
     *
     * @param db: The SQLite database being created.
     */
    @Override
    public void onCreate(SQLiteDatabase db) {
        // Execute the SQL strings to generate the empty tables in the database.
        db.execSQL(CREATE_TABLE_USERS);
        db.execSQL(CREATE_TABLE_INVENTORY);
    }

    /**
     * This is called when the database needs to be upgraded (changing DATABASE_VERSION)
     * This handles schema changes, such as adding/removing tables.
     *
     * @param db: The SQLite database being upgraded.
     * @param oldVersion: The old database version number.
     * @param newVersion: The new database version number.
     */
    @Override
    public void onUpgrade(SQLiteDatabase db, int oldVersion, int newVersion) {
        // If the database version changes, existing tables are dropped to remove old data.
        db.execSQL("DROP TABLE IF EXISTS " + TABLE_USERS);
        db.execSQL("DROP TABLE IF EXISTS " + TABLE_INVENTORY);

        // Call onCreate to recreate the tables with the new schema
        onCreate(db);
    }


    // **********
    // User Authentication Methods
    // **********

    /**
     * ENHANCEMENT: Generates a secure salted hash for passwords.
     * Ensures plain-text passwords are never stored in the database.
     */
    private String hashPassword(String password, byte[] salt) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            md.update(salt);
            byte[] hashedBytes = md.digest(password.getBytes());
            // Convert to Base64 so it can be stored as a text string
            return Base64.encodeToString(hashedBytes, Base64.NO_WRAP);
        } catch (Exception e) {
            e.printStackTrace();
            return null;
        }
    }

    /**
     * Adds a new user to the 'users' table in the database.
     * Generates a random salt, hashes the user's password, and
     * stores them together separated by a colon.
     *
     * @param username: The username entered by the user.
     * @param password: The password entered by the user.
     * @return true if the user was inserted successfully. False if error occurred.
     */
    public boolean addUser(String username, String password) {
        // Get a writable instance of the database to insert data into
        SQLiteDatabase db = this.getWritableDatabase();

        // ContentValues acts as a dictionary to hold data (key-value pairs)
        ContentValues values = new ContentValues();

        // ENHANCEMENT: Generate a random salt and hash the password.
        // Solves critical flaw of storing plain-text passwords.
        byte[] salt = new byte[16];
        new SecureRandom().nextBytes(salt);
        String saltBase64 = Base64.encodeToString(salt, Base64.NO_WRAP);
        String hashedPassword = hashPassword(password, salt);

        // Store the salt and hash together in a password column
        String securePassword = saltBase64 + ":" + hashedPassword;

        values.put(COLUMN_USERNAME, username);
        values.put(COLUMN_PASSWORD, securePassword);

        long result = db.insert(TABLE_USERS, null, values);
        db.close();
        return result != -1;
    }

    /**
     * Verifies if a given username / password match a record in the database
     * using the extracted salt and password hash.
     *
     * @param username: The username entered by the user attempting to log in.
     * @param password: The password entered by the user attempting to log in.
     * @return true if a match is found, false otherwise.
     */
    public boolean checkUser(String username, String password) {
        // Get a readable instance of the database. (not writable)
        SQLiteDatabase db = this.getReadableDatabase();
        String[] columns = { COLUMN_PASSWORD };

        // Only query using username. Password verified manually.
        String selection = COLUMN_USERNAME + " = ?";
        String[] selectionArgs = { username };

        Cursor cursor = db.query(TABLE_USERS, columns, selection, selectionArgs, null, null, null);

        boolean isMatch = false;

        // If the username exists in the database
        if (cursor.moveToFirst()) {
            // Retrieve the stored salt and hash string
            String storedPassword = cursor.getString(cursor.getColumnIndexOrThrow(COLUMN_PASSWORD));
            String[] parts = storedPassword.split(":"); // Separate hash and salt

            if (parts.length == 2) {
                // ENHANCEMENT: Decode the stored salt and hash the incoming
                // password to see if it matches the stored hash.
                byte[] salt = Base64.decode(parts[0], Base64.NO_WRAP);
                String expectedHash = parts[1];
                String actualHash = hashPassword(password, salt);

                // Verifies credentials
                if (expectedHash != null && expectedHash.equals(actualHash)) {
                    isMatch = true;
                }
            }
        }
        cursor.close();
        db.close();
        return isMatch;
    }


    // **********
    // Inventory CRUD Methods
    // **********
    // ENHANCEMENT: CRUD methods updated to utilize the new columns for sync.

    /**
     * CREATE: Adds a new item to the inventory database.
     *
     * @param itemName: The name of the new inventory item.
     * @param quantity: The initial stock of the item.
     * @param description: Brief description of the item.
     * @return true if the item was successfully inserted into the database. False if error.
     */
    public boolean addItem(String itemName, int quantity, String description) {
        // Get a writable instance of the database to insert data.
        SQLiteDatabase db = this.getWritableDatabase();
        // ContentValues maps the variables to correct database columns
        ContentValues values = new ContentValues();

        // ENHANCEMENT: Generate a UUIDv4 and Unix timestamp for offline sync tracking
        String syncId = UUID.randomUUID().toString();
        long currentTime = System.currentTimeMillis();

        values.put(COLUMN_SYNC_ID, syncId);
        values.put(COLUMN_ITEM_NAME, itemName);
        values.put(COLUMN_ITEM_QUANTITY, quantity);
        values.put(COLUMN_ITEM_DESCRIPTION, description);
        values.put(COLUMN_LAST_MODIFIED, currentTime);
        // is_dirty (1) and is_deleted (0) are handled automatically
        // by the table DEFAULTS

        // Insert the new row into the inventory table.
        long result = db.insert(TABLE_INVENTORY, null, values);

        // Close the database connection.
        db.close();

        // Return true if the insert was successful (not -1).
        return result != -1;
    }

    /**
     * READ: Retrieves all inventory items to be displayed in the UI grid.
     *
     * @return A Cursor object containing all rows from the inventory table.
     */
    public Cursor getAllItems() {
        // Get a readable instance of the database.
        SQLiteDatabase db = this.getReadableDatabase();

        // ENHANCEMENT: Only query items that have not been soft-deleted (tombstone)
        // Ensures deleted items are hidden from the UI but kept in the database
        // for accurate sync.
        String selection = COLUMN_IS_DELETED + " = 0";

        // Execute a query to retrieve all columns and rows from the inventory table
        // except the items that have been soft-deleted.
        // Database is not closed because the Cursor needs to remain open
        // in order to feed data into the UI (RecyclerView)
        return db.query(TABLE_INVENTORY, null, selection, null, null, null, null);
    }

    /**
     * UPDATE: Change the quantity of a specific inventory item.
     * Also flags the item as dirty for sync.
     *
     * @param itemId: The unique database ID of the item to update.
     * @param newQuantity: The new stock of the item.
     * @return true if the item was successfully updated, false otherwise.
     */
    public boolean updateItemQuantity(long itemId, int newQuantity) {
        // Get a writable instance of the database.
        SQLiteDatabase db = this.getWritableDatabase();

        // Add new quantity to a ContentValues object
        ContentValues values = new ContentValues();

        // ENHANCEMENT: Update the quantity, refresh the timestamp,
        // and flag the item as dirty for sync.
        values.put(COLUMN_ITEM_QUANTITY, newQuantity);
        values.put(COLUMN_LAST_MODIFIED, System.currentTimeMillis());
        values.put(COLUMN_IS_DIRTY, 1);

        String selection = COLUMN_ITEM_ID + " = ?";
        String[] selectionArgs = { String.valueOf(itemId) };

        int rowsUpdated = db.update(TABLE_INVENTORY, values, selection, selectionArgs);
        db.close();
        return rowsUpdated > 0;
    }

    /**
     * DELETE: Soft-delete an item and flag it as deleted for sync purposes.
     *
     * @param itemId: The unique database ID of the item to delete.
     * @return true if the item was successfully deleted, false otherwise.
     */
    public boolean deleteItem(long itemId) {
        // Get a writable instance of the database.
        SQLiteDatabase db = this.getWritableDatabase();
        ContentValues values = new ContentValues();

        // ENHANCEMENT: Perform a soft delete.
        // Flags the item as deleted and dirty rather than destroying the record.
        // During the next sync, MongoDB will read the tombstone and delete the record.
        values.put(COLUMN_IS_DELETED, 1);
        values.put(COLUMN_IS_DIRTY, 1);
        values.put(COLUMN_LAST_MODIFIED, System.currentTimeMillis());

        String selection = COLUMN_ITEM_ID + " = ?";
        String[] selectionArgs = { String.valueOf(itemId) };

        // UPDATE not DELETE
        int rowsDeleted = db.update(TABLE_INVENTORY, values, selection, selectionArgs);

        db.close();

        // Return true if at least one row was deleted.
        return rowsDeleted > 0;
    }

    // **********
    // Sync Bridge Helper Methods
    // **********

    /**
     * Retrieves all inventory records including soft-delete tombstones as a JSONArray
     * matching the desktop SyncEngine schema.
     */
    public JSONArray getAllItemsForSync() {
        JSONArray itemsArray = new JSONArray();
        SQLiteDatabase db = this.getReadableDatabase();
        Cursor cursor = db.query(TABLE_INVENTORY, null, null, null, null, null, null);

        try {
            int syncIdIdx = cursor.getColumnIndexOrThrow(COLUMN_SYNC_ID);
            int nameIdx = cursor.getColumnIndexOrThrow(COLUMN_ITEM_NAME);
            int qtyIdx = cursor.getColumnIndexOrThrow(COLUMN_ITEM_QUANTITY);
            int descIdx = cursor.getColumnIndexOrThrow(COLUMN_ITEM_DESCRIPTION);
            int modIdx = cursor.getColumnIndexOrThrow(COLUMN_LAST_MODIFIED);
            int delIdx = cursor.getColumnIndexOrThrow(COLUMN_IS_DELETED);

            while (cursor.moveToNext()) {
                JSONObject obj = new JSONObject();
                obj.put("sync_id", cursor.getString(syncIdIdx));
                obj.put("item_name", cursor.getString(nameIdx));
                obj.put("quantity", cursor.getInt(qtyIdx));
                obj.put("description", cursor.isNull(descIdx) ? "" : cursor.getString(descIdx));
                obj.put("last_modified", cursor.getLong(modIdx));
                obj.put("is_deleted", cursor.getInt(delIdx) == 1);
                itemsArray.put(obj);
            }
        } catch (Exception e) {
            e.printStackTrace();
        } finally {
            cursor.close();
        }

        return itemsArray;
    }

    /**
     * Applies outgoing records returned by the desktop SyncEngine inside a single
     * SQLite transaction. Explicitly sets is_dirty = 0 to prevent sync loops.
     */
    public void upsertSyncedItems(JSONArray outgoingItems) throws Exception {
        SQLiteDatabase db = this.getWritableDatabase();
        db.beginTransaction();
        try {
            for (int i = 0; i < outgoingItems.length(); i++) {
                JSONObject item = outgoingItems.getJSONObject(i);
                String syncId = item.getString("sync_id");

                ContentValues values = new ContentValues();
                values.put(COLUMN_SYNC_ID, syncId);
                values.put(COLUMN_ITEM_NAME, item.getString("item_name"));
                values.put(COLUMN_ITEM_QUANTITY, item.getInt("quantity"));
                values.put(COLUMN_ITEM_DESCRIPTION, item.optString("description", ""));
                values.put(COLUMN_LAST_MODIFIED, (long) item.getDouble("last_modified"));
                values.put(COLUMN_IS_DELETED, item.getBoolean("is_deleted") ? 1 : 0);
                values.put(COLUMN_IS_DIRTY, 0);

                // Update existing row by sync_id; insert if it does not exist locally
                int rowsUpdated = db.update(
                        TABLE_INVENTORY,
                        values,
                        COLUMN_SYNC_ID + " = ?",
                        new String[]{ syncId }
                );
                if (rowsUpdated == 0) {
                    db.insert(TABLE_INVENTORY, null, values);
                }
            }
            db.setTransactionSuccessful();
        } finally {
            db.endTransaction();
        }
    }

    /**
     * Marks all local records as clean (is_dirty = 0) after a successful sync.
     */
    public void markAllItemsSynced() {
        SQLiteDatabase db = this.getWritableDatabase();
        ContentValues values = new ContentValues();
        values.put(COLUMN_IS_DIRTY, 0);
        db.update(TABLE_INVENTORY, values, COLUMN_IS_DIRTY + " = 1", null);
    }


}


/*
* References:
* OWASP. (2026). SQL Injection Prevention Cheat Sheet. OWASP Cheat Sheet Series. https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html
 */
