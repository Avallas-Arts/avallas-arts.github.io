"""
Author: Sara Taylor
Course: CS-499 Capstone
Description: Local HTTP sync bridge. Uses JWT-authenticated endpoints on
localhost (127.0.0.1) so the Android emulator (via adb reverse tcp:5000) 
can sync SQLite records with desktop MongoDB using SyncEngine without 
blocking the Tkinter UI.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pymongo.errors import PyMongoError

MAX_CONTENT_LENGTH = 1_048_576 # 1 MB cap to defend against oversized payloads


class _SyncRequestHandler(BaseHTTPRequestHandler):
    """
    Handles incoming JSON HTTP requests for health checks,
    authentication, and inventory sync.
    """

    def _send_json(self, status_code, payload):
        # Serializes a dict to JSON and writes an HTTP response.
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self):
        """
        Returns (data, error_tuple) where error_tuple is (status_code, message) or None.
        """
        content_length_header = self.headers.get("Content-Length", "0")
        try:
            content_length = int(content_length_header)
        except ValueError:
            return None, (400, "Invalid Content-Length header.")

        if content_length < 0:
            return None, (400, "Invalid Content-Length value.")

        if content_length > MAX_CONTENT_LENGTH:
            return None, (413, "Request payload exceeds 1 MB limit.")

        raw_body = self.rfile.read(content_length)
        if not raw_body:
            return {}, None

        try:
            return json.loads(raw_body.decode("utf-8")), None
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None, (400, "Request body must be valid UTF-8 JSON.")

    def _extract_bearer_token(self):
        # Extract JWT string from 'Authorization: Bearer <token>' header.
        auth_header = self.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return None
        token = auth_header[7:].strip()
        return token if token else None

    def do_GET(self):
        # GET /health: Connectivity check for Android emulator.
        if self.path == "/health":
            self._send_json(200, {"status": "ok"})
            return

        self._send_json(404, {"error": "Endpoint not found."})

    def do_POST(self):
        # Routes POST requests to login or authenticated sync handlers.
        if self.path == "/auth/login":
            self._handle_login()
        elif self.path == "/sync":
            self._handle_sync()
        else:
            self._send_json(404, {"error": "Endpoint not found."})

    def _handle_login(self):
        """
        POST /auth/login
        Verifies credentials against MongoDB + bcrypt and returns signed JWT.
        """
        data, err = self._read_json_body()
        if err:
            self._send_json(err[0], {"error": err[1]})
            return
        if not isinstance(data, dict):
            self._send_json(400, {"error": "JSON object expected."})
            return

        username = str(data.get("username", "")).strip()
        password = str(data.get("password", ""))

        if not username or not password:
            self._send_json(400, {"error": "Username and password are required."})
            return

        try:
            # Verify credentials using DatabaseManager's bcrypt helper
            if not self.server.db_manager.verify_user(username, password):
                # Generic error prevents username enumeration
                self._send_json(401, {"error": "Invalid username or password."})
                return

            token = self.server.security_manager.generate_sync_token(username)
            self._send_json(200, {"token": token, "username": username})
        except PyMongoError:
            self._send_json(500, {"error": "Database error occurred during authentication."})

    def _handle_sync(self):
        """
        POST /sync
        Validates the Bearer JWT, runs SyncEngine.reconcile() on incoming mobile
        records, notifies the desktop UI, and returns outgoing delta records.
        """
        token = self._extract_bearer_token()
        if not token:
            self._send_json(401, {"error": "Missing or malformed Authorization header."})
            return

        # Verify JWT signature and expiration before SyncEngine
        token_result = self.server.security_manager.verify_sync_token(token)
        if not token_result.get("success"):
            self._send_json(401, {"error": token_result.get("error", "Invalid or expired sync token.")})
            return

        data, err = self._read_json_body()
        if err:
            self._send_json(err[0], {"error": err[1]})
            return

        if not isinstance(data, dict) or "items" not in data:
            self._send_json(400, {"error": "Payload must be a JSON object with an 'items' list."})
            return

        try:
            result = self.server.sync_engine.reconcile(data["items"])
        except ValueError as e:
            self._send_json(400, {"error": str(e)})
            return
        except PyMongoError:
            self._send_json(500, {"error": "Database error during synchronization."})
            return

        # Notify the Tkinter dashboard to refresh on its own main thread
        if self.server.on_sync_complete:
            self.server.on_sync_complete(result["stats"])

        self._send_json(200, {
            "status": "synced",
            "outgoing_items": result["outgoing_items"],
            "stats": result["stats"]
        })


class _InventoryHTTPServer(ThreadingHTTPServer):
    """
    ThreadingHTTPServer subclass that holds injected backend services.
    """

    def __init__(
        self,
        server_address,
        request_handler_class,
        db_manager,
        security_manager,
        sync_engine,
        on_sync_complete = None
    ):
        super().__init__(server_address, request_handler_class)
        self.db_manager = db_manager
        self.security_manager = security_manager
        self.sync_engine = sync_engine
        self.on_sync_complete = on_sync_complete


class SyncServer:
    """
    Manages the lifecycle of the local background HTTP sync bridge.
    """

    def __init__(
        self,
        db_manager,
        security_manager,
        sync_engine,
        host = "127.0.0.1",
        port = 5000
    ):
        self.db_manager = db_manager
        self.security_manager = security_manager
        self.sync_engine = sync_engine
        self.host = host
        self.port = port

        self._httpd = None
        self._thread = None
        self._on_sync_complete = None

    @property
    def is_running(self):
        return self._httpd is not None and self._thread is not None and self._thread.is_alive()

    def set_sync_callback(self, callback):
        # Registers or clears a callback triggered after each successful sync.
        self._on_sync_complete = callback
        if self._httpd is not None:
            self._httpd.on_sync_complete = callback

    def start(self):
        # Starts the HTTP server on a background daemon thread.
        if self.is_running:
            return

        self._httpd = _InventoryHTTPServer(
            (self.host, self.port),
            _SyncRequestHandler,
            db_manager = self.db_manager,
            security_manager = self.security_manager,
            sync_engine = self.sync_engine,
            on_sync_complete = self._on_sync_complete
        )
        self._thread = threading.Thread(target = self._httpd.serve_forever, daemon = True)
        self._thread.start()

    def stop(self):
        # Cleanly shuts down the background HTTP server and releases the port.
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
            self._thread = None