"""Fixtures compartidas: fakes in-memory de todos los puertos."""
from __future__ import annotations

import copy
import uuid

import pytest

from incidencias.application.ports import (
    IncidenciaRepository,
    NotificationPort,
    PasswordHasher,
    StoragePort,
    UsuarioRepository,
)
from incidencias.domain.entities import Incidencia, Usuario
from incidencias.domain.value_objects import EstadoIncidencia, Rol


class FakeUsuarioRepo(UsuarioRepository):
    def __init__(self):
        self._data: dict[str, Usuario] = {}

    def get(self, usuario_id):
        return self._data.get(usuario_id)

    def get_por_email(self, email):
        return next((u for u in self._data.values() if u.email == email), None)

    def save(self, usuario):
        self._data[usuario.id] = usuario


class FakeIncidenciaRepo(IncidenciaRepository):
    def __init__(self):
        self._data: dict[str, Incidencia] = {}

    def get(self, incidencia_id):
        inc = self._data.get(incidencia_id)
        return copy.deepcopy(inc) if inc else None

    def save(self, inc):
        self._data[inc.id] = copy.deepcopy(inc)

    def list_por_creador(self, creador_id):
        return [copy.deepcopy(i) for i in self._data.values() if i.creador_id == creador_id]

    def list_por_comunidad(self, comunidad_id):
        return [copy.deepcopy(i) for i in self._data.values() if i.comunidad_id == comunidad_id]

    def list_por_estados(self, estados):
        return [copy.deepcopy(i) for i in self._data.values() if i.estado in estados]


class FakeStorage(StoragePort):
    def __init__(self):
        self.data: dict[str, bytes] = {}

    def guardar(self, key, contenido):
        self.data[key] = contenido

    def leer(self, key):
        return self.data[key]


class FakeNotifier(NotificationPort):
    def __init__(self):
        self.enviadas: list[dict] = []

    def notificar(self, *, destinatario, asunto, cuerpo):
        self.enviadas.append({"a": destinatario, "asunto": asunto, "cuerpo": cuerpo})


class FakeHasher(PasswordHasher):
    def hash(self, password):
        return f"hash::{password}"

    def verificar(self, password, password_hash):
        return password_hash == f"hash::{password}"


def _usuario(rol: Rol, comunidad="jardin-del-sol", **kw) -> Usuario:
    uid = kw.pop("id", str(uuid.uuid4()))
    return Usuario(
        id=uid,
        email=kw.pop("email", f"{uid[:8]}@test.local"),
        nombre=kw.pop("nombre", f"Usuario {rol}"),
        rol=rol,
        comunidad_id=comunidad,
        password_hash=kw.pop("password_hash", "hash::secreta"),
        **kw,
    )


@pytest.fixture
def vecino():
    return _usuario(Rol.VECINO, nombre="Vecina Carmen")


@pytest.fixture
def otro_vecino():
    return _usuario(Rol.VECINO, nombre="Vecino Paco")


@pytest.fixture
def presidente():
    return _usuario(Rol.PRESIDENTE, nombre="Presidente Bloque 3")


@pytest.fixture
def presidente_otra_comunidad():
    return _usuario(Rol.PRESIDENTE, comunidad="otra-comunidad")


@pytest.fixture
def admin():
    return _usuario(Rol.ADMIN, comunidad="administracion", nombre="Fincas Admin")


@pytest.fixture
def usuarios_repo(vecino, otro_vecino, presidente, presidente_otra_comunidad, admin):
    repo = FakeUsuarioRepo()
    for u in (vecino, otro_vecino, presidente, presidente_otra_comunidad, admin):
        repo.save(u)
    return repo


@pytest.fixture
def incidencias_repo():
    return FakeIncidenciaRepo()


@pytest.fixture
def storage():
    return FakeStorage()


@pytest.fixture
def notifier():
    return FakeNotifier()


PNG_MINIMO = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c6360000002000148afa4710000000049454e44ae426082"
)
PDF_MINIMO = b"%PDF-1.4\n%%EOF\n"
