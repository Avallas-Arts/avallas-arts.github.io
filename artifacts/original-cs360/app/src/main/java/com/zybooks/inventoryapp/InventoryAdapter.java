package com.zybooks.inventoryapp;

import android.content.Context;
import android.database.Cursor;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.recyclerview.widget.RecyclerView;

/**
 * InventoryAdapter connects the database Cursor to RecyclerView.
 * Uses the ViewHolder pattern to recycle UI rows as the user scrolls.
 */
public class InventoryAdapter extends RecyclerView.Adapter<InventoryAdapter.InventoryViewHolder> {

    private Context context;
    private Cursor cursor;
    private OnItemClickListener listener;

    /**
     * Interface to handle button clicks inside the RecyclerView.
     * Passes back to InventoryActivity where database operations occur.
     */
    public interface OnItemClickListener {
        void onIncrease(long id, int currentQty);
        void onDecrease(long id, int currentQty);
        void onDelete(long id);
    }

    /**
     * Constructor for the adapter.
     *
     * @param context: The application context.
     * @param cursor: The database cursor containing inventory items.
     * @param listener: The listener for button clicks.
     */
    public InventoryAdapter(Context context, Cursor cursor, OnItemClickListener listener) {
        this.context = context;
        this.cursor = cursor;
        this.listener = listener;
    }

    /**
     * Called when the RecyclerView needs an empty row layout created.
     */
    @NonNull
    @Override
    public InventoryViewHolder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        // Inflate the item_inventory.xml blueprint into an actual View object
        View view = LayoutInflater.from(context).inflate(R.layout.item_inventory, parent, false);
        return new InventoryViewHolder(view);
    }

    /**
     * Called when the RecyclerView needs to populate a row with specific data.
     */
    @Override
    public void onBindViewHolder(@NonNull InventoryViewHolder holder, int position) {
        // Move the cursor to the correct row position
        if (!cursor.moveToPosition(position)) {
            return;
        }

        // Extract data from the cursor using the column names defined in the helper
        long id = cursor.getLong(cursor.getColumnIndexOrThrow(InventoryDatabaseHelper.COLUMN_ITEM_ID));
        String name = cursor.getString(cursor.getColumnIndexOrThrow(InventoryDatabaseHelper.COLUMN_ITEM_NAME));
        int quantity = cursor.getInt(cursor.getColumnIndexOrThrow(InventoryDatabaseHelper.COLUMN_ITEM_QUANTITY));

        // Populate the UI elements in the row
        holder.tvName.setText(name);
        holder.tvQuantity.setText(String.valueOf(quantity));

        // Set up the Increase button click listener
        holder.btnIncrease.setOnClickListener(v -> {
            if (listener != null) {
                listener.onIncrease(id, quantity);
            }
        });

        // Set up the Decrease button click listener
        holder.btnDecrease.setOnClickListener(v -> {
            if (listener != null) {
                listener.onDecrease(id, quantity);
            }
        });

        // Set up the Delete button click listener
        holder.btnDelete.setOnClickListener(v -> {
            if (listener != null) {
                listener.onDelete(id);
            }
        });
    }

    /**
     * Returns the total number of items in the database.
     */
    @Override
    public int getItemCount() {
        return (cursor != null) ? cursor.getCount() : 0;
    }

    /**
     * Swaps out the old cursor with a new one when the database is updated.
     * Forces RecyclerView to refresh and show the new data.
     *
     * @param newCursor The updated cursor.
     */
    public void swapCursor(Cursor newCursor) {
        if (cursor != null) {
            cursor.close();
        }
        cursor = newCursor;
        if (newCursor != null) {
            // Notify the adapter that the underlying data changed, triggering a UI refresh
            notifyDataSetChanged();
        }
    }

    /**
     * The ViewHolder class holds references to the UI elements within a single row.
     * Prevents the app from having to repeatedly look up the IDs as the user scrolls.
     */
    public class InventoryViewHolder extends RecyclerView.ViewHolder {
        TextView tvName;
        TextView tvQuantity;
        Button btnIncrease;
        Button btnDecrease;
        Button btnDelete;

        public InventoryViewHolder(@NonNull View itemView) {
            super(itemView);
            // Map the variables to the specific IDs inside item_inventory.xml
            tvName = itemView.findViewById(R.id.tvItemName);
            tvQuantity = itemView.findViewById(R.id.tvItemQuantity);
            btnIncrease = itemView.findViewById(R.id.btnIncrease);
            btnDecrease = itemView.findViewById(R.id.btnDecrease);
            btnDelete = itemView.findViewById(R.id.btnDelete);
        }
    }
}