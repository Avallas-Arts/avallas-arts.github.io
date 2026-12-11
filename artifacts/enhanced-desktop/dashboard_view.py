"""
Author: Sara Taylor
Course: CS-499 Capstone
Description: The main inventory dashboard for the inventory system desktop application.
Displays active inventory records in a sortable, searchable Treeview grid,
highlights out of stock items, and adds action buttons for CRUD operations,
and clean session logout.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from pymongo.errors import PyMongoError

import uuid
from item_dialogs import AddItemDialog, UpdateQuantityDialog


class DashboardView(ttk.Frame):
    """
    The main inventory management screen.
    Displays active (non soft deleted) inventory items and delegates
    operations to the controller's DatabaseManager instance.
    """

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        # Local cache of active items to support instant client-side search filtering
        self.active_items = []
        self.search_var = tk.StringVar()

        self._build_ui()
        self.controller.sync_server.set_sync_callback(self._on_sync_from_thread)
        self._update_sync_ui()
        self.refresh_inventory()

    def _build_ui(self):
        """
        Constructs the header bar, search / action toolbar, inventory grid,
        and summary status footer.
        """

        # ---------------
        # TOP HEADER BAR
        # ---------------
        header_frame = ttk.Frame(self)
        header_frame.pack(fill = "x", pady = (0, 10))

        title_label = ttk.Label(
            header_frame,
            text = "Inventory Dashboard",
            font = ("Segoe UI", 16, "bold")
        )
        title_label.pack(side = "left")

        logout_btn = ttk.Button(
            header_frame,
            text = "Logout",
            command = self._handle_logout,
            width = 10
        )
        logout_btn.pack( side = "right")

        user_label = ttk.Label(
            header_frame,
            text = f"Signed in as: {self.controller.current_user}",
            font = ("Segoe UI", 10)
        )
        user_label.pack(side = "right", padx = (0, 15))

        ttk.Separator(self, orient = "horizontal").pack(fill = "x", pady = (0, 10))
        # TOP HEADER END

        # ---------------
        # SEARCH / ACTION TOOLBAR
        # ---------------
        toolbar_frame = ttk.Frame(self)
        toolbar_frame.pack(fill = "x", pady = (0,10))

        ttk.Label(toolbar_frame, text = "Search").pack(side = "left", padx = (0,5))
        search_entry = ttk.Entry(
            toolbar_frame,
            textvariable = self.search_var,
            width = 28
        )
        search_entry.pack(side = "left", padx = (0,10))
        # Trigger the live filtering whenever the search text changes
        self.search_var.trace_add("write", lambda *args: self._apply_filter())

        # Refresh the inventory screen
        refresh_btn = ttk.Button(
            toolbar_frame,
            text = "Refresh",
            command = self.refresh_inventory,
            width = 10
        )
        refresh_btn.pack(side = "left")

        # Toggle the local HTTP Sync Bridge for the Android emulator
        self.sync_btn = ttk.Button(
            toolbar_frame,
            text = "Start Sync Bridge",
            command = self._toggle_sync_server,
            width = 16
        )
        self.sync_btn.pack(side = "left", padx = (8, 6))

        self.sync_status_label = ttk.Label(
            toolbar_frame,
            text = "Bridge: Offline",
            font = ("Segoe UI", 9)
        )
        self.sync_status_label.pack(side = "left")

        # CRUD action buttons (right aligned)
        delete_btn = ttk.Button(
            toolbar_frame,
            text = "Delete Item",
            command = self._handle_delete_item,
            width = 14
        )
        delete_btn.pack(side = "right", padx = (5,0))

        update_btn = ttk.Button(
            toolbar_frame,
            text = "Update Quantity",
            command = self._handle_update_quantity,
            width = 16
        )
        update_btn.pack(side = "right", padx = (5, 0))

        add_btn = ttk.Button(
            toolbar_frame,
            text = "Add Item",
            command = self._handle_add_item,
            width = 14
        )
        add_btn.pack(side = "right")
        # SEARCH / ACTION TOOLBAR END

        # ---------------
        # INVENTORY TABLE
        # ---------------
        table_frame = ttk.Frame(self)
        table_frame.pack(fill = "both", expand = True)

        columns = ("item_name", "quantity", "description", "last_modified", "sync_status")
        self.tree = ttk.Treeview(
            table_frame,
            columns = columns,
            show = "headings",
            selectmode = "browse"
        )

        # Column Headings
        self.tree.heading("item_name", text = "Item Name")
        self.tree.heading("quantity", text = "Quantity")
        self.tree.heading("description", text = "Description")
        self.tree.heading("last_modified", text = "Last Modified")
        self.tree.heading("sync_status", text = "Sync Status")

        # Column sizing and alignment
        self.tree.column("item_name", width = 180, anchor = "w")
        self.tree.column("quantity", width = 80, anchor = "center")
        self.tree.column("description", width = 260, anchor = "w")
        self.tree.column("last_modified", width = 150, anchor = "center")
        self.tree.column("sync_status", width = 110, anchor = "center")

        # Add visual highlight for out of stock items where Quantity == 0
        self.tree.tag_configure("out_of_stock", background = "#f8d7da", foreground = "#842029")

        # Add a vertical scrollbar
        scrollbar = ttk.Scrollbar(table_frame, orient = "vertical", command = self.tree.yview)
        self.tree.configure(yscrollcommand = scrollbar.set)

        self.tree.pack(side = "left", fill = "both", expand = True)
        scrollbar.pack(side = "right", fill = "y")
        # INVENTORY TABLE END

        # ---------------
        # FOOTER STATUS BAR
        # ---------------

        self.status_bar = ttk.Label(
            self,
            text = "Loading inventory...",
            font = ("Segoe UI", 9),
            anchor = "w"
        )
        self.status_bar.pack(fill = "x", pady = (8, 0))
        # FOOTER STATUS BAR END


    def refresh_inventory(self):
        """
        Fetches all active, non soft deleted, items from MongoDB 
        and refreshes the grid.
        """
        try:
            self.active_items = self.controller.db_manager.get_active_items()
        except PyMongoError as e:
            messagebox.showerror(
                "Database Error",
                f"Failed to load inventory items:\n\n{e}"
            )
            return

        self._apply_filter()

    def _apply_filter(self):
        """
        Filters cached inventory items by the typed search query.
        Repopulates the Treeview.
        """
        query = self.search_var.get().strip().lower()

        if query:
            filtered = [
                item for item in self.active_items
                if query in item.get("item_name", "").lower()
                or query in item.get("description", "").lower()
            ]
        else:
            filtered = self.active_items

        self._populate_tree(filtered)

    def _populate_tree(self, items):
        """
        Clears and repopulates the Treeview rows.
        Uses each item's UUIDv4 sync_id as the Treeview row ID for O(1) lookups.
        """
        # Clear the existing rows
        for row_id in self.tree.get_children():
            self.tree.delete(row_id)

        out_of_stock_count = 0

        for item in items:
            sync_id = item["sync_id"]
            name = item.get("item_name", "")
            quantity = item.get("quantity", 0)
            description = item.get("description", "")
            formatted_time = self._format_timestamp(item.get("last_modified"))
            sync_status = "Pending Sync" if item.get("is_dirty", False) else "Synced"

            tags = ()
            if quantity == 0:
                tags = ("out_of_stock",)
                out_of_stock_count += 1

            self.tree.insert(
                "",
                "end",
                iid = sync_id,
                values = (name, quantity, description, formatted_time, sync_status),
                tags = tags
            )

        # Update footer summary
        self.status_bar.config(
            text = f"Showing {len(items)} out of {len(self.active_items)} active items | "
            f"Out of stock: {out_of_stock_count}"
        )

    def _format_timestamp(self, epoch_ms):
        """
        Converts UTC epoch milliseconds into a readable local date/time string.
        Improves user experience.
        """
        if not epoch_ms:
            return "-"
        try:
            dt = datetime.fromtimestamp(epoch_ms / 1000.0)
            return dt.strftime("%Y-%m-%d %H:%M")
        except (ValueError, TypeError, OSError):
            return "-"

    def _get_selected_sync_id(self):
        """
        Returns the sync_id of the currently highlighted row or None
        if nothing is highlighted.
        """
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("No selection", "Please select an inventory item first")
            return None
        return selection[0]

    def _handle_logout(self):
        """
        Clear the active user session and JWT.
        Returns to the login screen.
        """
        self.controller.clear_session()
        self.controller.show_login()


    # ---------------
    # CRUD OPERATIONS
    # ---------------

    def _handle_add_item(self):
        """
        Opens the AddItemDialog, generates a UUIDv4 sync_id, and inserts the new
        record into MongoDB before refreshing the dashboard grid.
        """
        dialog = AddItemDialog(self)
        self.wait_window(dialog)

        if dialog.result is None:
            return

        item_name, quantity, description = dialog.result
        sync_id = str(uuid.uuid4())

        try:
            self.controller.db_manager.add_item(sync_id, item_name, quantity, description)
            self.refresh_inventory()
        except PyMongoError as e:
            messagebox.showerror("Database Error", f"Could not add item:\n\n{e}")

    def _handle_update_quantity(self):
        """
        Opens UpdateQuantityDialog for the selected item, updates its quantity,
        and sync flags in MongoDB.
        """
        sync_id = self._get_selected_sync_id()
        if not sync_id:
            return

        # Read the current name and quantity directly from the selected Treeview row
        row_values = self.tree.item(sync_id, "values")
        item_name = row_values[0]
        current_quantity = int(row_values[1])

        dialog = UpdateQuantityDialog(self, item_name, current_quantity)
        self.wait_window(dialog)

        # Explicitly check 'is not None' because 0 is a valid quantity
        if dialog.result is None:
            return

        try:
            self.controller.db_manager.update_item_quantity(sync_id, dialog.result)
            self.refresh_inventory()
        except PyMongoError as e:
            messagebox.showerror("Database Error", f"Could not update quantity:\n\n{e}")

    def _handle_delete_item(self):
        """
        Prompts for confirmation, then soft-deletes (tombstones) the selected item
        so the deletion can propagate to the Android app during future syncs.
        """
        sync_id = self._get_selected_sync_id()
        if not sync_id:
            return

        row_values = self.tree.item(sync_id, "values")
        item_name = row_values[0]

        confirmed = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete '{item_name}'?"
        )
        if not confirmed:
            return

        try:
            self.controller.db_manager.soft_delete_item(sync_id)
            self.refresh_inventory()
        except PyMongoError as e:
            messagebox.showerror("Database Error", f"Could not delete item:\n\n{e}")


    # ---------------
    # SYNC BRIDGE CONTROLS
    # ---------------

    def _toggle_sync_server(self):
        # Starts or stops the background HTTP sync bridge.
        server = self.controller.sync_server
        if server.is_running:
            server.stop()
        else:
            try:
                server.start()
            except OSError as e:
                messagebox.showerror(
                    "Sync Bridge Error",
                    f"Could not start local sync server on port {server.port}:\n\n{e}"
                )
        self._update_sync_ui()

    def _update_sync_ui(self):
        # Updates the Sync Bridge button label and live status indicator.
        server = self.controller.sync_server
        if server.is_running:
            self.sync_btn.config(text = "Stop Sync Bridge")
            self.sync_status_label.config(
                text = f"Bridge: Online ({server.host}:{server.port})",
                foreground = "#198754"
            )
        else:
            self.sync_btn.config(text = "Start Sync Bridge")
            self.sync_status_label.config(
                text = "Bridge: Offline",
                foreground = "#6c757d"
            )

    def _on_sync_from_thread(self, stats):
        """
        Thread-safe bridge callback invoked by SyncServer's background HTTP thread.
        Schedules the Tkinter UI refresh on the main thread using after().
        """
        self.after(0, lambda: self._apply_sync_refresh(stats))

    def _apply_sync_refresh(self, stats):
        # Refreshes the Treeview on the main UI thread and displays sync counts.
        self.refresh_inventory()
        now_str = datetime.now().strftime("%H:%M:%S")
        self.sync_status_label.config(
            text = (
                f"Synced at {now_str} "
                f"(+{stats['inserted_to_desktop']} new, "
                f"{stats['updated_on_desktop']} upd, "
                f"{stats['pushed_to_mobile']} sent)"
            ),
            foreground = "#198754"
        )