"""Adjuntos en filesystem local, fuera del webroot, con clave UUID.

Defensa en profundidad contra path traversal: la clave debe ser un UUID válido.
"""
import uuid
from pathlib import Path

from incidencias.application.ports import StoragePort
from incidencias.domain.exceptions import AdjuntoInvalido, AdjuntoNoEncontrado


class LocalFilesystemStorage(StoragePort):
    def __init__(self, base_path: Path):
        self._base = Path(base_path)
        self._base.mkdir(parents=True, exist_ok=True)

    def _ruta(self, key: str) -> Path:
        try:
            uuid.UUID(key)  # rechaza '../../etc/passwd' y similares
        except ValueError as e:
            raise AdjuntoInvalido("Clave de almacenamiento inválida") from e
        return self._base / key

    def guardar(self, key: str, contenido: bytes) -> None:
        self._ruta(key).write_bytes(contenido)

    def leer(self, key: str) -> bytes:
        ruta = self._ruta(key)
        if not ruta.exists():
            raise AdjuntoNoEncontrado(key)
        return ruta.read_bytes()
