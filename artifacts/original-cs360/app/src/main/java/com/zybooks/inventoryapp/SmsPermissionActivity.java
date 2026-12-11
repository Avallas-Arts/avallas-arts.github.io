package com.zybooks.inventoryapp;

import android.Manifest;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.widget.Button;
import android.widget.Toast;

import androidx.annotation.NonNull;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.app.ActivityCompat;

public class SmsPermissionActivity extends AppCompatActivity {

    // Unique request code to identify the specific permission request
    private static final int SMS_PERMISSION_CODE = 100;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_sms_permission);

        // Link the buttons from the XML layout
        Button btnAllow = findViewById(R.id.btnAllow);
        Button btnDeny = findViewById(R.id.btnDeny);

        // **********
        // Allow button logic
        // **********
        btnAllow.setOnClickListener(v -> {
            // Request the SMS permission directly from the Android system
            ActivityCompat.requestPermissions(SmsPermissionActivity.this,
                    new String[]{Manifest.permission.SEND_SMS},
                    SMS_PERMISSION_CODE);
        });

        // **********
        // Deny button logic
        // **********
        btnDeny.setOnClickListener(v -> {
            // If denied, notify the user and proceed to the inventory screen.
            Toast.makeText(this, "SMS notifications disabled.", Toast.LENGTH_SHORT).show();
            goToInventory();
        });
    }

    /**
     * Android method catches the user's response to the official system permission popup.
     */
    @Override
    public void onRequestPermissionsResult(int requestCode, @NonNull String[] permissions, @NonNull int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);

        if (requestCode == SMS_PERMISSION_CODE) {
            // Check if the user tapped "Allow" on the system popup
            if (grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                Toast.makeText(this, "SMS Permission Granted!", Toast.LENGTH_SHORT).show();
            } else {
                Toast.makeText(this, "SMS Permission Denied.", Toast.LENGTH_SHORT).show();
            }
            // Regardless of the choice, user routed to main dashboard
            goToInventory();
        }
    }

    /**
     * Helper method to navigate to the Inventory grid and close the permission screen.
     */
    private void goToInventory() {
        Intent intent = new Intent(SmsPermissionActivity.this, InventoryActivity.class);
        startActivity(intent);

        // finish() makes sure the user can't hit the "Back" button to return to the permission screen
        finish();
    }
}