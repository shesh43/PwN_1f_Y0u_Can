import unittest
from urllib.parse import parse_qs, urlsplit

from fastapi import HTTPException, Request
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app import models
from app.auth import create_access_token, hash_password, verify_password
from app.routers.auth_router import forgot_password, reset_password
from app.schemas import ForgotPasswordIn, ResetPasswordIn


class PasswordResetFlowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        models.Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.user = models.User(
            email="patient@example.test",
            hashed_password=hash_password("OldPassword123!"),
            full_name="Test Patient",
            role="patient",
        )
        self.db.add(self.user)
        self.db.commit()
        self.db.refresh(self.user)

    def tearDown(self):
        self.db.close()
        models.Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def test_host_header_link_resets_password_once(self):
        request = Request({
            "type": "http",
            "method": "POST",
            "scheme": "http",
            "server": ("localhost", 8000),
            "client": ("127.0.0.1", 12345),
            "path": "/api/v2/auth/forgot-password",
            "headers": [(b"host", b"attacker.example")],
        })

        result = forgot_password(
            ForgotPasswordIn(email=self.user.email),
            request,
            self.db,
        )

        self.assertTrue(result["reset_link"].startswith(
            "http://attacker.example/api/v2/auth/reset-password-page?"
        ))
        token = parse_qs(urlsplit(result["reset_link"]).query)["token"][0]

        reset_password(ResetPasswordIn(token=token, new_password="NewPassword123!"), self.db)
        self.assertTrue(verify_password("NewPassword123!", self.user.hashed_password))

        with self.assertRaises(HTTPException):
            reset_password(ResetPasswordIn(token=token, new_password="AnotherPassword123!"), self.db)

    def test_access_token_cannot_be_used_as_reset_token(self):
        token = create_access_token(self.user)

        with self.assertRaises(HTTPException) as raised:
            reset_password(ResetPasswordIn(token=token, new_password="NewPassword123!"), self.db)

        self.assertEqual(raised.exception.status_code, 401)
