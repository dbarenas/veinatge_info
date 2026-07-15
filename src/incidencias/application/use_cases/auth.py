"""Caso de uso de autenticación."""
from __future__ import annotations

from dataclasses import dataclass

from incidencias.application.ports import PasswordHasher, UsuarioRepository
from incidencias.domain.entities import Usuario
from incidencias.domain.exceptions import CredencialesInvalidas


@dataclass
class Autenticar:
    usuarios: UsuarioRepository
    hasher: PasswordHasher

    def ejecutar(self, *, email: str, password: str) -> Usuario:
        usuario = self.usuarios.get_por_email(email.strip().lower())
        # Verificación en tiempo ~constante: hashear siempre aunque no exista
        hash_a_comprobar = (
            usuario.password_hash
            if usuario
            else "$argon2id$v=19$m=65536,t=3,p=4$AAAAAAAAAAAAAAAAAAAAAA$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
        )
        ok = self.hasher.verificar(password, hash_a_comprobar)
        if not usuario or not ok or not usuario.activo:
            raise CredencialesInvalidas("Email o contraseña incorrectos")
        return usuario
