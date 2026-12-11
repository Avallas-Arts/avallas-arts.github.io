"""
Author: Sara Taylor
Course: CS-499 Capstone
Description: Authentication view, including login and registration, for the inventory system
desktop application. Enforces input validation, password masking, and generic
authentication error messaging to align with security best practices.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from pymongo.errors import PyMongoError


class LoginView(ttk.Frame):
    """
    The user authentication screen.
    Communicates exclusively with the main controller's database and session managers.
    """

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        # Tkinter variables for a clean two-way bind with entry widgets
        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()

        self._build_ui()

    def _build_ui(self):
        """
        Constructs a centered login card using the grid geometry manager.
        """
        # Configure the outer frame to center the card vertically / horizontally.
        self.columnconfigure(0, weight = 1)
        self.rowconfigure(0, weight = 1)

        card = ttk.Frame(self, padding = 30, relief = "groove")
        card.grid(row = 0, column = 0)

        # Header
        title_label = ttk.Label(
            card, 
            text = "Avalla's Inventory System",
            font = ("Segoe UI", 16, "bold")
        )
        title_label.grid(row = 0, column = 0, columnspan = 2, pady = (0, 5))

        subtitle_label = ttk.Label(
            card, 
            text = "Sign in to access inventory management.",
            font = ("Segoe UI", 10)
        )
        subtitle_label.grid( row = 1, column = 0, columnspan = 2, pady = (0,20))

        # Username field
        ttk.Label(card, text = "Username").grid(row = 2, column = 0, sticky = "w", pady = 5)
        self.username_entry = ttk.Entry(card, textvariable = self.username_var, width = 30)
        self.username_entry.grid(row = 2, column = 1, pady = 5, padx = (10, 0))
        self.username_entry.focus()
        
        # Password field
        ttk.Label(card, text = "Password").grid( row = 3, column = 0, sticky = "w", pady = 5)
        self.password_entry = ttk.Entry(
            card,
            textvariable = self.password_var,
            show = "*", # Password masking
            width = 30
        )
        self.password_entry.grid(row = 3, column = 1, pady = 5, padx = (10, 0))

        # Bind the Enter key so users can submit their credentials without using the mouse.
        # Improves user experience.
        self.password_entry.bind("<Return>", lambda event: self._handle_login())

        # Inline status label for non-intrusive feedback
        self.status_label = ttk.Label(card, text = "", foreground = "red")
        self.status_label.grid(row = 4, column = 0, columnspan = 2, pady = (10, 0))

        # action buttons
        button_frame = ttk.Frame(card)
        button_frame.grid(row = 5, column = 0, columnspan = 2, pady = (10,0))

        login_btn = ttk.Button(button_frame, text = "Login", command = self._handle_login, width = 14)
        login_btn.pack(side = "left", padx = 5)

        register_btn = ttk.Button(
            button_frame,
            text = "Create Account",
            command = self._handle_register,
            width = 14
        )
        register_btn.pack(side = "left", padx = 5)

    def _validate_inputs(self, is_registration = False):
        """
        Input validation before database calls are made.
        Returns (username, password) if valid, or (None, None) if invalid.
        """
        username = self.username_var.get().strip()
        password = self.password_var.get()

        if not username or not password:
            self.status_label.config(text = "Username and password are required.", foreground = "red")
            return None, None

        if is_registration and len(password) < 8:
            self.status_label.config(
                text = "Password must be at least 8 characters long.", # Improve password security
                foreground = "red"
            )
            return None, None

        return username, password

    def _handle_login(self):
        """
        Authenticates user credentials against MongoDB database using bcrypt verification.
        """
        username, password = self._validate_inputs(is_registration = False)
        if not username:
            return

        try:
            is_valid = self.controller.db_manager.verify_user(username, password)
        except PyMongoError as e:
            messagebox.showerror("Database error", f"Unable to verify credentials:\n\n{e}")
            return

        if is_valid:
            # Generate the session JWT and transition to the dashboard view
            self.controller.set_session(username)
            self.controller.show_dashboard()
        else:
            # Security best practice: Use a generic error to prevent username enumeration.
            self.status_label.config(text = "Invalid username or password.", foreground = "red")
            self.password_var.set("") # Clear the sensitive input on failure.


    def _handle_register(self):
        """
        Registers a new desktop account with salted bcrypt hashing.
        """
        username, password = self._validate_inputs(is_registration = True)
        if not username:
            return

        try:
            created = self.controller.db_manager.register_user(username, password)
        except PyMongoError as e:
            messagebox.showerror("Database Error", f"Unable to register account:\n\n{e}")
            return

        if created:
            self.status_label.config(
                text = "Account created successfully. Please log in.",
                foreground = "green"
            )
            self.password_var.set("") # Clear password for security
        else:
            self.status_label.config(
                text = "That username is already taken.", # Username must be unique
                foreground = "red"
            )