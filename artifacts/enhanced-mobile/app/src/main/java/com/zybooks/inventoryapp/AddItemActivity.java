package com.zybooks.inventoryapp;

import android.os.Bundle;
import android.widget.Button;
import android.widget.EditText;
import android.widget.Toast;

import androidx.appcompat.app.AppCompatActivity;

/**
 * Handles the user interface for creating new inventory items.
 */
public class AddItemActivity extends AppCompatActivity {

    // Declare UI elements matching the IDs from activity_add_item.xml
    private EditText etName;
    private EditText etQuantity;
    private EditText etDescription;
    private Button btnSave;
    private Button btnCancel;

    // Declare the database helper
    private InventoryDatabaseHelper dbHelper;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        // Connect the Java class to the XML layout screen
        setContentView(R.layout.activity_add_item);

        // Initialize the database helper instance
        dbHelper = new InventoryDatabaseHelper(this);

        // Link the variables to the specific UI elements
        etName = findViewById(R.id.etItemName);
        etQuantity = findViewById(R.id.etItemQuantity);
        etDescription = findViewById(R.id.etItemDescription);
        btnSave = findViewById(R.id.btnSaveItem);
        btnCancel = findViewById(R.id.btnCancel);


        // **********
        // Save button logic
        // **********
        // Allows the user to add items to the database.
        btnSave.setOnClickListener(v -> {
            // Retrieve text from the input fields and remove leading/trailing whitespace
            String name = etName.getText().toString().trim();
            String quantityString = etQuantity.getText().toString().trim();
            String description = etDescription.getText().toString().trim();

            // Make sure none of the fields are empty
            if (name.isEmpty() || quantityString.isEmpty() || description.isEmpty()) {
                Toast.makeText(AddItemActivity.this, "Please fill out all fields.", Toast.LENGTH_SHORT).show();
                return; // Stop execution if fields are missing
            }

            // Convert the quantity string into an integer
            // Defensive validation: try/catch input validation
            int quantity;
            try {
                quantity = Integer.parseInt(quantityString);
                if (quantity < 0) {
                    Toast.makeText(AddItemActivity.this, "Quantity cannot be negative.", Toast.LENGTH_SHORT).show();
                    return;
                }
            } catch (NumberFormatException e) {
                Toast.makeText(AddItemActivity.this, "Please enter a valid whole number.", Toast.LENGTH_SHORT).show();
                return;
            }

            // Try to insert the new item into the database
            boolean isInserted = dbHelper.addItem(name, quantity, description);

            if (isInserted) {
                Toast.makeText(AddItemActivity.this, "Item Saved", Toast.LENGTH_SHORT).show();
                // finish() closes this activity and returns the user back to the InventoryActivity
                finish();
            } else {
                Toast.makeText(AddItemActivity.this, "Error saving item.", Toast.LENGTH_SHORT).show();
            }
        });

        // **********
        // Cancel button logic
        // **********
        btnCancel.setOnClickListener(v -> {
            // Close this activity without saving data, returning to the grid screen
            finish();
        });
    }
}