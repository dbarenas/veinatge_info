"""Sesiones firmadas en cookie HttpOnly con itsdangerous.

Sin estado en servidor: apto para servidor pequeño. El payload lleva
user_id + csrf; la firma con clave secreta impide manipulación.
"""
import secrets

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

COOKIE_NAME = "inc_session"


class SessionManager:
    def __init__(self, secret_key: str, max_age_s: int):
        self._serializer = URLSafeTimedSerializer(secret_key, salt="inc-session-v1")
        self.max_age_s = max_age_s

    def crear(self, user_id: str) -> tuple[str, str]:
        csrf = secrets.token_urlsafe(32)
        token = self._serializer.dumps({"uid": user_id, "csrf": csrf})
        return token, csrf

    def leer(self, token: str) -> dict | None:
        try:
            return self._serializer.loads(token, max_age=self.max_age_s)
        except (BadSignature, SignatureExpired):
            return None
