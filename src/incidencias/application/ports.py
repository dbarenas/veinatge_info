"""Puertos (interfaces). Los casos de uso dependen SOLO de estas abstracciones."""
from __future__ import annotations

from abc import ABC, abstractmethod

from incidencias.domain.entities import Incidencia, Usuario
from incidencias.domain.value_objects import EstadoIncidencia


class UsuarioRepository(ABC):
    @abstractmethod
    def get(self, usuario_id: str) -> Usuario | None: ...

    @abstractmethod
    def get_por_email(self, email: str) -> Usuario | None: ...

    @abstractmethod
    def save(self, usuario: Usuario) -> None: ...


class IncidenciaRepository(ABC):
    @abstractmethod
    def get(self, incidencia_id: str) -> Incidencia | None: ...

    @abstractmethod
    def save(self, incidencia: Incidencia) -> None: ...

    @abstractmethod
    def list_por_creador(self, creador_id: str) -> list[Incidencia]: ...

    @abstractmethod
    def list_por_comunidad(self, comunidad_id: str) -> list[Incidencia]: ...

    @abstractmethod
    def list_por_estados(
        self, estados: frozenset[EstadoIncidencia]
    ) -> list[Incidencia]: ...


class StoragePort(ABC):
    """Almacenamiento binario de adjuntos. La clave es opaca (UUID)."""

    @abstractmethod
    def guardar(self, key: str, contenido: bytes) -> None: ...

    @abstractmethod
    def leer(self, key: str) -> bytes: ...


class NotificationPort(ABC):
    @abstractmethod
    def notificar(self, *, destinatario: str, asunto: str, cuerpo: str) -> None: ...


class PasswordHasher(ABC):
    @abstractmethod
    def hash(self, password: str) -> str: ...

    @abstractmethod
    def verificar(self, password: str, password_hash: str) -> bool: ...
