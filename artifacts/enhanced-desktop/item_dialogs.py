"""
Author: Sara Taylor
Course: CS-499 Capstone
Description: Modal dialog windows for creating inventory items and
updating quantities. Enforces defensive UI-level input validation
before database calls.
"""

import tkinter as tk
from tkinter import ttk

def _center_over_parent(dialog, parent):
    """
    Centers a Toplevel dialog window over its parent application window.
    Better user experience.
    """
    # Force Tkinter to calculate the dialog's actual width and height first
    dialog.update_idletasks()
    root = parent.winfo_toplevel()

    dialog_width = dialog.winfo_reqwidth()
    dialog_height = dialog.winfo_reqheight()

    x = root.winfo_rootx() + (root.winfo_width() // 2) - (dialog_width // 2)
    y = root.winfo_rooty() + (root.winfo_height() // 2) - (dialog_height // 2)

    # Set only the +x+y position so the dialog keeps its natural size
    dialog.geometry(f"+{x}+{y}")




class AddItemDialog(tk.Toplevel):
    """
    Modal popup dialog for adding a new inventory item.
    Stores validated (item_name, quantity, description) in self.result, or None if cancelled.
    """

    def __init__(self, parent):
        super().__init__(parent)
        self.title("Add New Inventory Item")
        self.resizable(False, False)

        # Modal behavior: stay on top of the parent window and block clicks behind it.
        self.transient(parent)
        self.grab_set()

        self.result = None

        self.name_var = tk.StringVar()
        self.quantity_var = tk.StringVar(value = "0")
        self.description_var = tk.StringVar()

        self._build_ui()
        _center_over_parent(self, parent)

        # Bind Escape to close cleanly
        self.bind("<Escape>", lambda event: self.destroy())


    def _build_ui(self):
        frame = ttk.Frame(self, padding = 20)
        frame.pack(fill = "both", expand = True)

        # Item name
        ttk.Label(frame, text = "Item Name:").grid(row = 0, column = 0, sticky = "w", pady = 5)
        name_entry = ttk.Entry(frame, textvariable = self.name_var, width = 32)
        name_entry.grid(row = 0, column = 1, pady = 5, padx = (10, 0))
        name_entry.focus()

        # Quantity
        ttk.Label(frame, text = "Quantity:").grid(row = 1, column = 0, sticky = "w", pady = 5)
        qty_entry = ttk.Entry(frame, textvariable = self.quantity_var, width = 32)
        qty_entry.grid(row = 1, column = 1, pady = 5, padx = (10, 0))

        # Description
        ttk.Label(frame, text = "Description:").grid(row = 2, column = 0, sticky = "w", pady = 5)
        desc_entry = ttk.Entry(frame, textvariable = self.description_var, width = 32)
        desc_entry.grid(row = 2, column = 1, pady = 5, padx = (10, 0))
        desc_entry.bind("<Return>", lambda event: self._on_save())

        # Inline error feedback
        self.error_label = ttk.Label(frame, text = "", foreground = "red")
        self.error_label.grid(row = 3, column = 0, columnspan = 2, pady = (8, 4))
        
        # Action buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row = 4, column = 0, columnspan = 2, pady = (10, 0))

        ttk.Button(btn_frame, text = "Save Item", command = self._on_save, width = 12).pack(side = "left", padx = 5)
        ttk.Button(btn_frame, text = "Cancel", command = self.destroy, width = 12).pack(side = "left", padx = 5)

    def _on_save(self):
        """
        Validates form inputs against the MongoDB $jsonSchema rules before closing.
        """
        item_name = self.name_var.get().strip()
        qty_text = self.quantity_var.get().strip()
        description = self.description_var.get().strip()

        if not item_name:
            self.error_label.config(text = "Item name is required.")
            return

        try:
            quantity = int(qty_text)
        except ValueError:
            self.error_label.config(text = "Quantity must be a whole number.")
            return

        if quantity < 0:
            self.error_label.config(text = "Quantity cannot be negative.")
            return

        self.result = (item_name, quantity, description)
        self.destroy()


class UpdateQuantityDialog(tk.Toplevel):
    """
    Modal popup dialog for updating the quantity of an existing item.
    Stores the validated integer in self.result or None if cancelled.
    """

    def __init__(self, parent, item_name, current_quantity):
        super().__init__(parent)
        self.title("Update Quantity")
        self.resizable(False, False)

        self.transient(parent)
        self.grab_set()

        self.result = None
        self.quantity_var = tk.StringVar(value = str(current_quantity))

        self._build_ui(item_name)
        _center_over_parent(self, parent)
        self.bind("<Escape>", lambda event: self.destroy())

    def _build_ui(self, item_name):
        frame = ttk.Frame(self, padding = 20)
        frame.pack(fill = "both", expand = True)

        ttk.Label(
            frame,
            text = f"Item: {item_name}",
            font = ("Segoe UI", 10, "bold")
        ).grid(row = 0, column = 0, columnspan = 2, sticky = "w", pady = (0, 10))

        ttk.Label(frame, text = "New Quantity:").grid(row = 1, column = 0, sticky = "w", pady = 5)
        qty_entry = ttk.Entry(frame, textvariable = self.quantity_var, width = 20)
        qty_entry.grid(row = 1, column = 1, pady = 5, padx = (10, 0))
        qty_entry.focus()
        qty_entry.select_range(0, "end")
        qty_entry.bind("<Return>", lambda event: self._on_save())

        self.error_label = ttk.Label(frame, text = "", foreground = "red")
        self.error_label.grid(row = 2, column = 0, columnspan = 2, pady = (8, 4))

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row = 3, column = 0, columnspan = 2, pady = (10, 0))

        ttk.Button(btn_frame, text = "Update", command = self._on_save, width = 12).pack(side = "left", padx = 5)
        ttk.Button(btn_frame, text = "Cancel", command = self.destroy, width = 12).pack(side = "left", padx = 5)

    def _on_save(self):
        """
        Validates that the new quantity is a non-negative integer.
        """
        qty_text = self.quantity_var.get().strip()

        try:
            new_quantity = int(qty_text)
        except ValueError:
            self.error_label.config(text = "Quantity must be a whole number.")
            return

        if new_quantity < 0:
            self.error_label.config(text = "Quantity cannot be negative.")
            return

        self.result = new_quantity
        self.destroy()