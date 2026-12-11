package com.zybooks.inventoryapp;

import android.content.Intent;
import android.database.Cursor;
import android.os.Bundle;
import android.widget.Button;
import android.widget.Toast;

import android.Manifest;
import android.content.pm.PackageManager;
import android.telephony.SmsManager;
import androidx.core.content.ContextCompat;

import androidx.appcompat.app.AppCompatActivity;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;

public class InventoryActivity extends AppCompatActivity {

    private InventoryDatabaseHelper dbHelper;
    private InventoryAdapter adapter;
    private RecyclerView recyclerView;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_inventory);

        // Initialize database helper
        dbHelper = new InventoryDatabaseHelper(this);

        // Link RecyclerView from the layout
        recyclerView = findViewById(R.id.recyclerViewInventory);

        // LinearLayoutManager positions the items vertically in the list
        recyclerView.setLayoutManager(new LinearLayoutManager(this));

        // Link the "Add New Item" button
        Button btnAddItem = findViewById(R.id.btnAddItem);

        // Navigate to the AddItemActivity when clicked
        btnAddItem.setOnClickListener(v -> {
            Intent intent = new Intent(InventoryActivity.this, AddItemActivity.class);
            startActivity(intent);
        });

        // Set up the RecyclerView with data from the database
        setupRecyclerView();
    }

    /**
     * Re-queries the database every time the user returns to this screen.
     * Makes sure the grid always shows the most up-to-date data,
     * especially after adding a new item on the add item screen.
     */
    @Override
    protected void onResume() {
        super.onResume();
        if (adapter != null) {
            adapter.swapCursor(dbHelper.getAllItems());
        }
    }

    /**
     * Initializes the adapter and defines exactly what happens when the
     * user taps the Increase, Decrease, or Delete buttons on any row.
     */
    private void setupRecyclerView() {
        // Retrieve all current items from the database
        Cursor cursor = dbHelper.getAllItems();

        // Create adapter and pass in the button click logic
        adapter = new InventoryAdapter(this, cursor, new InventoryAdapter.OnItemClickListener() {

            @Override
            public void onIncrease(long id, int currentQty) {
                // Add 1 to the current quantity and update the database
                int newQty = currentQty + 1;
                dbHelper.updateItemQuantity(id, newQty);
                // Refresh the screen to show the new number
                adapter.swapCursor(dbHelper.getAllItems());
            }

            @Override
            public void onDecrease(long id, int currentQty) {
                // Prevent the stock from dropping below zero
                if (currentQty > 0) {
                    int newQty = currentQty - 1;
                    dbHelper.updateItemQuantity(id, newQty);
                    adapter.swapCursor(dbHelper.getAllItems());

                    // Notify user when stock is reduced to zero.
                    if (newQty == 0) {
                        Toast.makeText(InventoryActivity.this, "Item reduced to zero!", Toast.LENGTH_SHORT).show();
                        // Trigger the SMS text message
                        sendSmsNotification();
                    }
                }
            }

            @Override
            public void onDelete(long id) {
                // Confirmation popup dialog to prevent accidental deletion
                new androidx.appcompat.app.AlertDialog.Builder(InventoryActivity.this)
                        .setTitle("Confirm Deletion")
                        .setMessage("Are you sure you want to permanently delete this item?")
                        // If the user taps "Yes", execute the deletion logic
                        .setPositiveButton("Yes", (dialog, which) -> {
                            // Remove the item from the database
                            dbHelper.deleteItem(id);
                            // Refresh the screen to remove the row
                            adapter.swapCursor(dbHelper.getAllItems());
                            Toast.makeText(InventoryActivity.this, "Item deleted", Toast.LENGTH_SHORT).show();
                        })
                        // If the user taps "No", close the dialog and do nothing
                        .setNegativeButton("No", null)
                        .show();
            }
        });

        // Attach the configured adapter to the RecyclerView
        recyclerView.setAdapter(adapter);
    }


    /**
     * Sends an SMS alert to notify the user of a zero-stock item.
     */
    private void sendSmsNotification() {
        // Check if the user actually granted the SMS permission
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.SEND_SMS) == PackageManager.PERMISSION_GRANTED) {
            try {
                // Get the default SMS manager from the Android system
                SmsManager smsManager = SmsManager.getDefault();

                // Using a standard 555 emulator number for testing purposes
                String phoneNumber = "5555555555";
                String message = "Inventory Alert: An item's stock has reached zero!";

                // Send the text message
                smsManager.sendTextMessage(phoneNumber, null, message, null, null);
                Toast.makeText(this, "SMS Alert Sent!", Toast.LENGTH_SHORT).show();

            } catch (Exception e) {
                Toast.makeText(this, "Failed to send SMS.", Toast.LENGTH_SHORT).show();
                e.printStackTrace();
            }
        }
        // If permission is denied, the code simply does nothing and skips this block.
    }
}