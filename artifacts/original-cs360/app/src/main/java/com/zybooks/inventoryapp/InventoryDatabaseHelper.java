package com.zybooks.inventoryapp;

/*
 *  This code establishes the SQLite database shell,
 *  defines the two required tables (users & inventory),
 *  and sets up the creation / upgrade logic.
*/

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;


/**
 * InventoryDatabaseHelper manages database creation and version management.
 * Extending SQLiteOpenHelper provides a shell for local SQLite database ops.
 */
public class InventoryDatabaseHelper extends SQLiteOpenHelper {
    // Define the database name and version.
    // Incrementing the version number will trigger the onUpgrade method.
    private static final String DATABASE_NAME = "inventory_app.db";
    private static final int DATABASE_VERSION = 1;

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
    public static final String COLUMN_ITEM_ID = "_id";
    public static final String COLUMN_ITEM_NAME = "item_name";
    public static final String COLUMN_ITEM_QUANTITY = "quantity";
    public static final String COLUMN_ITEM_DESCRIPTION = "description";

    // **********
    // SQL Creation Strings
    // **********
    // Construct the SQL statement to create the users table.
    // _id is auto-incrementing integer to add a unique identifier to each user
    private static final String CREATE_TABLE_USERS =
            "CREATE TABLE " + TABLE_USERS + " (" +
                    COLUMN_USER_ID + " INTEGER PRIMARY KEY AUTOINCREMENT, " +
                    COLUMN_USERNAME + " TEXT UNIQUE, " + // UNIQUE prevents duplicate usernames
                    COLUMN_PASSWORD + " TEXT)";

    // Construct the SQL statement to create the inventory table
    // _id is auto-incrementing integer to add a unique identifier to each item
    private static final String CREATE_TABLE_INVENTORY =
            "CREATE TABLE " + TABLE_INVENTORY + " (" +
                    COLUMN_ITEM_ID + " INTEGER PRIMARY KEY AUTOINCREMENT, " +
                    COLUMN_ITEM_NAME + " TEXT, " +
                    COLUMN_ITEM_QUANTITY + " INTEGER, " +
                    COLUMN_ITEM_DESCRIPTION + " TEXT)";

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
     * Adds a new user to the 'users' table in the database.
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
        // Place username/password into ContentValues object. Map to correct columns.
        values.put(COLUMN_USERNAME, username);
        values.put(COLUMN_PASSWORD, password);

        // Try to insert the new row into the users table.
        // If insert fails, returns -1. (IE if the username already exists)
        long result = db.insert(TABLE_USERS, null, values);

        // Close the database connection (Java best practice)
        db.close();

        // Return true (success) if the result is not -1 (failed insert).
        return result != -1;
    }

    /**
     * Verifies if a given username / password match a record in the database.
     *
     * @param username: The username entered by the user attempting to log in.
     * @param password: The password entered by the user attempting to log in.
     * @return true if a match is found, false otherwise.
     */
    public boolean checkUser(String username, String password) {
        // Get a readable instance of the database. (not writable)
        SQLiteDatabase db = this.getReadableDatabase();

        // Define columns for query. Only need ID to verify record exists.
        String[] columns = { COLUMN_USER_ID };

        // Define the WHERE clause to look for the specific username / password.
        // Using "?" prevents SQL injection attacks (security best practice (OWASP, 2026))
        String selection = COLUMN_USERNAME + " = ?" + " AND " + COLUMN_PASSWORD + " = ?";

        // Provide the string values that will replace "?"
        String[] selectionArgs = { username, password };

        // Execute the database query. A Cursor is returned, used to iterate through the results.
        Cursor cursor = db.query(TABLE_USERS, columns, selection, selectionArgs, null, null, null);

        // Count the number of returned rows. If greater than 0, credentials match.
        int cursorCount = cursor.getCount();

        // Close the cursor and database to prevent memory leaks.
        cursor.close();
        db.close();

        // Return true if a matching user was found.
        return cursorCount > 0;
    }


    // **********
    // Inventory CRUD Methods
    // **********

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
        values.put(COLUMN_ITEM_NAME, itemName);
        values.put(COLUMN_ITEM_QUANTITY, quantity);
        values.put(COLUMN_ITEM_DESCRIPTION, description);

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

        // Execute a query to retrieve all columns and rows from the inventory table.
        // Database is not closed because the Cursor needs to remain open
        // in order to feed data into the UI (RecyclerView)
        return db.query(TABLE_INVENTORY, null, null, null, null, null, null);
    }

    /**
     * UPDATE: Change the quantity of a specific inventory item.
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
        values.put(COLUMN_ITEM_QUANTITY, newQuantity);

        // Define the WHERE clause to ensure only the specific item is updated.
        String selection = COLUMN_ITEM_ID + " = ?";
        String[] selectionArgs = { String.valueOf(itemId) };

        // Execute update.
        // Returns the number of rows updated by the query.
        int rowsUpdated = db.update(TABLE_INVENTORY, values, selection, selectionArgs);

        db.close();

        // Return true if at least one row was updated.
        return rowsUpdated > 0;
    }

    /**
     * DELETE: Remove a specific item from the database.
     *
     * @param itemId: The unique database ID of the item to delete.
     * @return true if the item was successfully deleted, false otherwise.
     */
    public boolean deleteItem(long itemId) {
        // Get a writable instance of the database.
        SQLiteDatabase db = this.getWritableDatabase();

        // Define the WHERE clause to ensure only the specific item is deleted.
        String selection = COLUMN_ITEM_ID + " = ?";
        String[] selectionArgs = { String.valueOf(itemId) };

        // Execute delete operation.
        // Returns the number of rows deleted.
        int rowsDeleted = db.delete(TABLE_INVENTORY, selection, selectionArgs);

        db.close();

        // Return true if at least one row was deleted.
        return rowsDeleted > 0;
    }

}


/*
* References:
* OWASP. (2026). SQL Injection Prevention Cheat Sheet. OWASP Cheat Sheet Series. https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html
 */
