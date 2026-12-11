/*
 * Author: Sara Taylor
 * Course: CS-499 Capstone
 * Description: Background HTTP sync client for the Android companion app.
 * Authenticates with the desktop SyncServer via JWT (/auth/login) and
 * synchronizes local SQLite records against desktop MongoDB (/sync).
 */

package com.zybooks.inventoryapp;

import android.os.Handler;
import android.os.Looper;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class SyncManager {

    // Routes through adb reverse tcp:5000 tcp:5000 to desktop localhost (127.0.0.1)
    // Addresses issue syncing with emulator and local desktop.
    private static final String BASE_URL = "http://127.0.0.1:5000";
    private static final int TIMEOUT_MS = 15000;

    private final InventoryDatabaseHelper dbHelper;
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    private String cachedJwtToken = null;

    public interface SyncCallback {
        void onSuccess(String summaryMessage);
        void onAuthRequired(String errorMessage);
        void onError(String errorMessage);
    }

    public SyncManager(InventoryDatabaseHelper dbHelper) {
        this.dbHelper = dbHelper;
    }

    public boolean hasCachedToken() {
        return cachedJwtToken != null && !cachedJwtToken.isEmpty();
    }

    public void clearToken() {
        cachedJwtToken = null;
    }

    /**
     * Authenticates with desktop /auth/login to obtain a signed JWT,
     * then executes a two-way inventory sync.
     */
    public void loginAndSync(String username, String password, SyncCallback callback) {
        executor.execute(() -> {
            try {
                JSONObject loginBody = new JSONObject();
                loginBody.put("username", username);
                loginBody.put("password", password);

                HttpResponse loginResp = postJson(BASE_URL + "/auth/login", loginBody.toString(), null);
                if (loginResp.statusCode != 200) {
                    String errMsg = extractError(loginResp.body, "Desktop login failed.");
                    mainHandler.post(() -> callback.onAuthRequired(errMsg));
                    return;
                }

                JSONObject loginJson = new JSONObject(loginResp.body);
                cachedJwtToken = loginJson.getString("token");

                performSyncOnCurrentThread(callback);

            } catch (Exception e) {
                e.printStackTrace();
                String detail = e.getClass().getSimpleName() + ": " + e.getMessage();
                mainHandler.post(() -> callback.onError(detail));
            }
        });
    }

    /**
     * Runs a two-way sync using the cached JWT token.
     */
    public void syncWithCachedToken(SyncCallback callback) {
        executor.execute(() -> {
            try {
                performSyncOnCurrentThread(callback);
            } catch (Exception e) {
                e.printStackTrace();
                String detail = e.getClass().getSimpleName() + ": " + e.getMessage();
                mainHandler.post(() -> callback.onError(detail));
            }
        });
    }

    private void performSyncOnCurrentThread(SyncCallback callback) throws Exception {
        JSONArray localItems = dbHelper.getAllItemsForSync();
        JSONObject payload = new JSONObject();
        payload.put("items", localItems);

        HttpResponse syncResp = postJson(BASE_URL + "/sync", payload.toString(), cachedJwtToken);

        if (syncResp.statusCode == 401) {
            // Token expired or invalid; prompt user to re-authenticate
            cachedJwtToken = null;
            String errMsg = extractError(syncResp.body, "Sync token expired. Please log in again.");
            mainHandler.post(() -> callback.onAuthRequired(errMsg));
            return;
        }

        if (syncResp.statusCode != 200) {
            String errMsg = extractError(syncResp.body, "Sync failed (HTTP " + syncResp.statusCode + ").");
            mainHandler.post(() -> callback.onError(errMsg));
            return;
        }

        JSONObject respJson = new JSONObject(syncResp.body);
        JSONArray outgoingItems = respJson.getJSONArray("outgoing_items");
        JSONObject stats = respJson.getJSONObject("stats");

        // Apply desktop updates locally and clear is_dirty flags
        dbHelper.upsertSyncedItems(outgoingItems);
        dbHelper.markAllItemsSynced();

        int received = outgoingItems.length();
        int sentNew = stats.optInt("inserted_to_desktop", 0);
        int sentUpd = stats.optInt("updated_on_desktop", 0);
        int conflicts = stats.optInt("conflicts_resolved", 0);

        String summary = "Synced! Received " + received
                + ", Sent " + (sentNew + sentUpd)
                + ", Conflicts resolved: " + conflicts;

        mainHandler.post(() -> callback.onSuccess(summary));
    }

    private HttpResponse postJson(String urlString, String jsonBody, String bearerToken) throws Exception {
        HttpURLConnection conn = (HttpURLConnection) new URL(urlString).openConnection();
        try {
            conn.setRequestMethod("POST");
            conn.setConnectTimeout(TIMEOUT_MS);
            conn.setReadTimeout(TIMEOUT_MS);
            conn.setDoOutput(true);
            conn.setRequestProperty("Content-Type", "application/json; charset=UTF-8");

            if (bearerToken != null) {
                conn.setRequestProperty("Authorization", "Bearer " + bearerToken);
            }

            byte[] outBytes = jsonBody.getBytes(StandardCharsets.UTF_8);
            conn.setFixedLengthStreamingMode(outBytes.length);

            try (OutputStream os = conn.getOutputStream()) {
                os.write(outBytes);
            }

            int statusCode = conn.getResponseCode();
            InputStream stream = (statusCode >= 200 && statusCode < 400)
                    ? conn.getInputStream()
                    : conn.getErrorStream();

            StringBuilder responseBuilder = new StringBuilder();
            if (stream != null) {
                try (BufferedReader reader = new BufferedReader(
                        new InputStreamReader(stream, StandardCharsets.UTF_8))) {
                    String line;
                    while ((line = reader.readLine()) != null) {
                        responseBuilder.append(line);
                    }
                }
            }

            return new HttpResponse(statusCode, responseBuilder.toString());
        } finally {
            conn.disconnect();
        }
    }

    private String extractError(String responseBody, String fallback) {
        try {
            JSONObject obj = new JSONObject(responseBody);
            return obj.optString("error", fallback);
        } catch (Exception e) {
            return fallback;
        }
    }

    private static class HttpResponse {
        final int statusCode;
        final String body;

        HttpResponse(int statusCode, String body) {
            this.statusCode = statusCode;
            this.body = body;
        }
    }
}