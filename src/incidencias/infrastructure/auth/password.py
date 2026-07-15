"""Hasher Argon2id (recomendación OWASP actual)."""
from argon2 import PasswordHasher as _Argon2
from argon2.exceptions import VerificationError, VerifyMismatchError, InvalidHashError

from incidencias.application.ports import PasswordHasher


class Argon2Hasher(PasswordHasher):
    def __init__(self):
        self._ph = _Argon2()  # argon2id por defecto

    def hash(self, password: str) -> str:
        return self._ph.hash(password)

    def verificar(self, password: str, password_hash: str) -> bool:
        try:
            return self._ph.verify(password_hash, password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False
