"""
Author: Sara Taylor
Course: CS-499 Capstone
Description: Main application controller for the Avalla's Inventory System desktop UI.
Implements single window frame-switching pattern and dependency injection
to separate UI presentation from database and security logic.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from pymongo.errors import PyMongoError

from database_manager import DatabaseManager
from auth_security import SecurityManager
from login_view import LoginView
from dashboard_view import DashboardView
from sync_engine import SyncEngine
from sync_server import SyncServer


class InventoryApp(tk.Tk):
    """
    Root application window and controller.
    Manages all shared backend services (database / security) and active UI views.
    """

    def __init__(self):
        super().__init__()
        # Track startup status to avoid TclErrors
        self.is_ready = False

        # Window configuration
        self.title("Avalla's Inventory System")
        self.geometry("900x600")
        self.minsize(750, 500)

        # Apply a clean, modern UI using a built-in ttk theme
        self.style = ttk.Style(self)
        if "clam" in self.style.theme_names():
            self.style.theme_use("clam")

        # Session state, populated after successful login
        self.current_user = None
        self.session_token = None

        # Dependency Injection: Initialize the backend managers once at startup
        # Uses try/except for error handling
        try:
            self.db_manager = DatabaseManager()
            # Ping the server immediately so any connection issues are caught
            self.db_manager.client.admin.command("ping")
        except PyMongoError as e:
            messagebox.showerror(
                "Database connection error.",
                f"Could not connect to the local MongoDB server. \n\nDetails: {e}"
            )
            self.destroy()
            return

        self.security_manager = SecurityManager()

        self.sync_engine = SyncEngine(self.db_manager)
        self.sync_server = SyncServer(
            self.db_manager,
            self.security_manager,
            self.sync_engine
        )

        # Guarantee clean HTTP server shutdown when the user closes the window
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # Main container frame where views, such as login and dashboard, will be swapped
        self.container = ttk.Frame(self, padding = 10)
        self.container.pack( fill = "both", expand = True)

        self.current_view = None

        # Show the login view
        self.show_login()

        # Set the status tracker to true for a successful startup
        self.is_ready = True

    def switch_view(self, view_class, **kwargs):
        """
        Destroys the currently active frame and loads a new view class
        into the main view container. Keeps memory usage clean
        and prevents stale UI states between user sessions.
        """
        self.sync_server.set_sync_callback(None)

        if self.current_view is not None:
            self.current_view.destroy()

        # Instantiate the new view. Pass "self" as the controller.
        self.current_view = view_class(self.container, controller = self, **kwargs)
        self.current_view.pack(fill = "both", expand = True)

    def set_session(self, username):
        """
        Stores the authenticated user and generates a signed JWT for the session.
        """
        self.current_user = username
        self.session_token = self.security_manager.generate_sync_token(username)

    def clear_session(self):
        """
        Clears the active user credentials and tokens when logging out,
        and stops the local sync bridge so it is not left listening.
        """
        self.current_user = None
        self.session_token = None
        self.sync_server.stop()

    def _on_close(self):
        """
        Cleanly stops the background HTTP sync server before closing the app.
        """
        self.sync_server.stop()
        self.destroy()

    def show_login(self):
        """
        Navigates to the login screen.
        """
        self.switch_view(LoginView)

    def show_dashboard(self):
        """
        Navigates to the main inventory dashboard.
        """
        self.switch_view(DashboardView)


   



if __name__ == "__main__":
    app = InventoryApp()
    # Avoid TclError if the window is destroyed on a failed connection
    if app.is_ready:
        app.mainloop()
