"""
Author: Sara Taylor
Course: CS-499 Capstone
Description: JSON Web Token (JWT) security layer for the Avalla's Inventory System.
Secures the sync bridge by authenticating network payloads.
"""

import jwt
from datetime import datetime, timedelta, timezone
import os
import secrets


class SecurityManager:
    def __init__(self):
        # The secret key is used to sign the tokens.
        self.SECRET_KEY = os.getenv("AVALLA_JWT_SECRET") or secrets.token_hex(32)
        self.ALGORITHM = "HS256"

    def generate_sync_token(self, username):
        """
        Generates a signed JWT when the user logs in.
        The token acts as a temporary digital key for the Android device to use
        when requesting a database sync.
        """
        # Set the token to expire in 2 hours to limit security vulnerabilities.
        expiration_time = datetime.now(timezone.utc) + timedelta(hours = 2)
        issued_at = datetime.now(timezone.utc)

        # The payload contains the data being securely transmitted.
        payload = {
            "sub": username,                    # User, subject
            "iat": issued_at.timestamp(),       # Issued at time
            "exp": expiration_time.timestamp()  # Expiration time
        }

        # Use cryptography to sign the payload using the secret key
        token = jwt.encode(payload, self.SECRET_KEY, algorithm = self.ALGORITHM)
        return token

    def verify_sync_token(self, token):
        """
        Validates incoming tokens from the Android device before
        allowing CRUD operations or sync.
        Stops unauthorized API access and data corruption.
        """
        try:
            # Try to decode the token.
            # PyJWT automatically verifies the signature and checks the
            # expiration timestamp.
            decoded_payload = jwt.decode(token, self.SECRET_KEY, algorithms = [self.ALGORITHM])

            # If successful, return username for the backend sync
            return {
                "success": True,
                "username": decoded_payload.get("sub")
            }

        except jwt.ExpiredSignatureError:
            # If the token's 2-hour window has passed.
            return {
                "success": False,
                "error": "Sync token has expired. Please log in again and retry sync."
            }

        except jwt.InvalidTokenError:
            # If the token was tampered with, is fake, or signed with the wrong key.
            return {
                "success": False,
                "error": "Invalid sync token. Access denied."
            }