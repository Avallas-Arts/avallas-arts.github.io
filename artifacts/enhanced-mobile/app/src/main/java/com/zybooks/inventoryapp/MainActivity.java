package com.zybooks.inventoryapp;

import android.os.Bundle;

import android.content.Intent;
import android.text.InputType;
import android.view.View;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.CompoundButton;
import android.widget.EditText;
import android.widget.Toast;

import androidx.activity.EdgeToEdge;
import androidx.annotation.NonNull;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;

public class MainActivity extends AppCompatActivity {

    // Declare UI elements
    // Names must match IDs from activity_main.xml
    private EditText etUsername;
    private EditText etPassword;
    private Button btnLogin;
    private Button btnNewUser;
    private CheckBox cbShowPassword;

    // Declare database helper for SQLite database
    private InventoryDatabaseHelper dbHelper;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        setContentView(R.layout.activity_main);
        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.main), (v, insets) -> {
            Insets systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars());
            v.setPadding(systemBars.left, systemBars.top, systemBars.right, systemBars.bottom);
            return insets;
        });

        // Initialize the database helper
        dbHelper = new InventoryDatabaseHelper(this);

        // Link the new variables to UI elements in activity_main.xml
        etUsername = findViewById(R.id.editTextText);
        etPassword = findViewById(R.id.editTextText2);
        btnLogin = findViewById(R.id.button);
        btnNewUser = findViewById(R.id.button2);
        cbShowPassword = findViewById(R.id.checkBox);


        // **********
        // Login button logic
        // **********

        // Checks username and password against the database
        btnLogin.setOnClickListener(new View.OnClickListener() {
           @Override
           public void onClick(View v) {
               // Retrieve text from the input field. Remove leading/trailing space.
               String user = etUsername.getText().toString().trim();
               String pass = etPassword.getText().toString().trim();

               // Make sure the fields are not empty
               if (user.isEmpty() || pass.isEmpty()) {
                   Toast.makeText(MainActivity.this, "Please enter all fields", Toast.LENGTH_SHORT).show();
               } else {
                   // Check credentials against the database.
                   boolean isValid = dbHelper.checkUser(user, pass);
                   if (isValid) {
                       Toast.makeText(MainActivity.this, "Login Successful", Toast.LENGTH_SHORT).show();

                       // Navigate to SMS Permission screen
                       Intent intent = new Intent(MainActivity.this, SmsPermissionActivity.class);
                       startActivity(intent);
                   } else {
                       Toast.makeText(MainActivity.this, "Invalid credentials", Toast.LENGTH_SHORT).show();
                   }
               }
           }
        });


        // **********
        // New user button logic
        // **********

        // Allows a new user to create a login username and password.
        btnNewUser.setOnClickListener(new View.OnClickListener() {
           @Override
           public void onClick(View v) {
               String user = etUsername.getText().toString().trim();
               String pass = etPassword.getText().toString().trim();

               if (user.isEmpty() || pass.isEmpty()) {
                   Toast.makeText(MainActivity.this, "Please enter all fields.", Toast.LENGTH_SHORT).show();
               } else {
                   // Try to add the new user to the database
                   boolean insertSuccessful = dbHelper.addUser(user, pass);
                   if (insertSuccessful) {
                       Toast.makeText(MainActivity.this, "User created successfully", Toast.LENGTH_SHORT).show();
                       // Clear the password field after creation (security best practice)
                       etPassword.setText("");
                   } else {
                       // If addUser returns false, the UNIQUE constraint failed.
                       Toast.makeText(MainActivity.this, "User creation failed. Username already exists.", Toast.LENGTH_SHORT).show();
                   }
               }
           }
        });


        // **********
        // Show password checkbox logic
        // **********

        // Allows the user to select the checkbox to show/hide the typed password.
        cbShowPassword.setOnCheckedChangeListener(new CompoundButton.OnCheckedChangeListener() {
            @Override
            public void onCheckedChanged(@NonNull CompoundButton buttonView, boolean isChecked) {
                if (isChecked) {
                    // Show the password
                    etPassword.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD);
                } else {
                    // Hide the password
                    etPassword.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
                }
                // Retain the typing cursor at the end of the text.
                etPassword.setSelection(etPassword.getText().length());
            }
        });
    }
}