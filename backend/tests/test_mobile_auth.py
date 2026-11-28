import unittest

from app import models
from app.auth import create_mobile_token, verify_mobile_token


class MobileTokenTests(unittest.TestCase):
    def test_default_mobile_token_verifies(self):
        user = models.User(
            id=42,
            email="mobile@example.test",
            hashed_password="not-used",
            full_name="Mobile Test",
            role="patient",
        )

        payload = verify_mobile_token(create_mobile_token(user))

        self.assertEqual(payload["sub"], "42")
        self.assertEqual(payload["type"], "access")
