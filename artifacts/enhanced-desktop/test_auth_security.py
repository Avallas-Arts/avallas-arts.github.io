"""
Author: Sara Taylor
Course: CS-499 Capstone
Description: Automated unit tests for the JWT security layer.
Proves tokens are securely generated, validated, and rejected if invalid.
"""

import unittest
import jwt
from datetime import datetime, timedelta, timezone
from auth_security import SecurityManager

class TestSecurityManager(unittest.TestCase):
    def setUp(self):
        """
        Initialize SecurityManager before each test run.
        """
        self.security_manager = SecurityManager()
        self.test_username = "test_user_2026"

    def test_generate_sync_token(self):
        """
        TEST 1:
        Prove the system can successfully generate a signed JWT.
        """
        token = self.security_manager.generate_sync_token(self.test_username)

        # A valid JWT is always three strings separated by periods (jwt.io, 2026).
        # Verify the structure exists.
        self.assertIsInstance(token, str) # Ensure the token is a string.
        self.assertEqual(len(token.split('.')), 3) # Split the strings and count the pieces.

    def test_verify_sync_token_success(self):
        """
        TEST 2:
        Proves that a valid unexpired token is correctly verified and decoded.
        """
        token = self.security_manager.generate_sync_token(self.test_username)
        result = self.security_manager.verify_sync_token(token)

        self.assertTrue(result["success"]) # Successful result from verify_sync_token()
        self.assertEqual(result["username"], self.test_username) # The decoded value is the same

    def test_verify_sync_token_invalid(self):
        """
        TEST 3:
        Proves that the system rejects incorrect / invalid tokens.
        """
        token = self.security_manager.generate_sync_token(self.test_username)

        # Alter the token by removing and replacing the last 5 characters.
        tampered_token = token[:-5] + "12345"

        result = self.security_manager.verify_sync_token(tampered_token)

        # Verification should fail and return the correct error message.
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Invalid sync token. Access denied.")

    def test_verify_sync_token_expired(self):
        """
        TEST 4:
        Proves that the system rejects expired tokens.
        """
        # Manually create a payload that expired an hour ago.
        expired_time = datetime.now(timezone.utc) - timedelta(hours = 1)
        payload = {
            "sub": self.test_username,
            "iat": (datetime.now(timezone.utc) - timedelta(hours = 2)).timestamp(), 
            "exp": expired_time.timestamp()
        }

        # Encode using the same secret key and algorithm.
        expired_token = jwt.encode(payload, self.security_manager.SECRET_KEY, algorithm = self.security_manager.ALGORITHM)

        result = self.security_manager.verify_sync_token(expired_token)

        # Verification should fail and return the correct error message.
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Sync token has expired. Please log in again and retry sync.")

if __name__ == '__main__':
    unittest.main()