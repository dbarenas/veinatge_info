"""Entidades del dominio. Dataclasses puras, sin ORM ni framework."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .exceptions import PermisoDenegado, TransicionInvalida
from .value_objects import (
    TRANSICIONES,
    Categoria,
    EstadoIncidencia,
    Rol,
    TipoAdjunto,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return str(uuid.uuid4())


@dataclass
class Usuario:
    id: str
    email: str
    nombre: str
    rol: Rol
    comunidad_id: str
    password_hash: str
    activo: bool = True


@dataclass
class CambioEstado:
    """Registro append-only del historial. Nunca se edita ni se borra."""

    id: str
    incidencia_id: str
    de: EstadoIncidencia | None
    a: EstadoIncidencia
    usuario_id: str
    comentario: str
    timestamp: datetime


@dataclass
class Comentario:
    id: str
    incidencia_id: str
    autor_id: str
    autor_nombre: str
    autor_rol: Rol
    texto: str
    timestamp: datetime


@dataclass
class Adjunto:
    id: str
    incidencia_id: str
    tipo: TipoAdjunto
    nombre_original: str
    storage_key: str  # UUID interno; nunca el nombre original
    mime: str
    tamano_bytes: int
    subido_por: str
    timestamp: datetime


@dataclass
class Incidencia:
    id: str
    titulo: str
    descripcion: str
    categoria: Categoria
    estado: EstadoIncidencia
    creador_id: str
    comunidad_id: str
    created_at: datetime
    updated_at: datetime
    historial: list[CambioEstado] = field(default_factory=list)
    comentarios: list[Comentario] = field(default_factory=list)
    adjuntos: list[Adjunto] = field(default_factory=list)

    # ---------- fábrica ----------
    @classmethod
    def reportar(
        cls,
        *,
        titulo: str,
        descripcion: str,
        categoria: Categoria,
        creador: Usuario,
    ) -> "Incidencia":
        ahora = _now()
        inc = cls(
            id=_new_id(),
            titulo=titulo.strip(),
            descripcion=descripcion.strip(),
            categoria=categoria,
            estado=EstadoIncidencia.NUEVA,
            creador_id=creador.id,
            comunidad_id=creador.comunidad_id,
            created_at=ahora,
            updated_at=ahora,
        )
        inc.historial.append(
            CambioEstado(
                id=_new_id(),
                incidencia_id=inc.id,
                de=None,
                a=EstadoIncidencia.NUEVA,
                usuario_id=creador.id,
                comentario="Incidencia reportada",
                timestamp=ahora,
            )
        )
        return inc

    # ---------- máquina de estados ----------
    def transicionar(
        self, *, nuevo_estado: EstadoIncidencia, usuario: Usuario, comentario: str = ""
    ) -> None:
        """Aplica una transición validando máquina de estados Y rol.

        El enforcement vive aquí, en el dominio: ningún router puede saltárselo.
        """
        clave = (self.estado, nuevo_estado)
        if clave not in TRANSICIONES:
            raise TransicionInvalida(
                f"No existe transición {self.estado} → {nuevo_estado}"
            )
        roles_autorizados = TRANSICIONES[clave]
        if usuario.rol not in roles_autorizados:
            raise PermisoDenegado(
                f"El rol {usuario.rol} no puede ejecutar {self.estado} → {nuevo_estado}"
            )
        # Un VECINO solo puede reabrir SUS incidencias
        if usuario.rol == Rol.VECINO and usuario.id != self.creador_id:
            raise PermisoDenegado("Un vecino solo puede actuar sobre sus incidencias")
        # Un PRESIDENTE solo actúa sobre incidencias de su comunidad
        if usuario.rol == Rol.PRESIDENTE and usuario.comunidad_id != self.comunidad_id:
            raise PermisoDenegado("Fuera de la comunidad del presidente")

        ahora = _now()
        self.historial.append(
            CambioEstado(
                id=_new_id(),
                incidencia_id=self.id,
                de=self.estado,
                a=nuevo_estado,
                usuario_id=usuario.id,
                comentario=comentario.strip(),
                timestamp=ahora,
            )
        )
        self.estado = nuevo_estado
        self.updated_at = ahora

    # ---------- visibilidad ----------
    def visible_para(self, usuario: Usuario) -> bool:
        from .value_objects import ESTADOS_VISIBLES_ADMIN

        if usuario.rol == Rol.ADMIN:
            return self.estado in ESTADOS_VISIBLES_ADMIN
        if usuario.rol == Rol.PRESIDENTE:
            return usuario.comunidad_id == self.comunidad_id
        return usuario.id == self.creador_id

    # ---------- comentarios / feedback ----------
    def comentar(self, *, autor: Usuario, texto: str) -> Comentario:
        if not self.visible_para(autor):
            raise PermisoDenegado("Sin acceso a esta incidencia")
        c = Comentario(
            id=_new_id(),
            incidencia_id=self.id,
            autor_id=autor.id,
            autor_nombre=autor.nombre,
            autor_rol=autor.rol,
            texto=texto.strip(),
            timestamp=_now(),
        )
        self.comentarios.append(c)
        self.updated_at = c.timestamp
        return c

    # ---------- adjuntos ----------
    def puede_adjuntar(self, usuario: Usuario, tipo: TipoAdjunto) -> bool:
        if tipo == TipoAdjunto.FACTURA:
            return usuario.rol == Rol.ADMIN and self.visible_para(usuario)
        # FOTO: creador, o presidente de la comunidad
        if usuario.rol == Rol.PRESIDENTE:
            return usuario.comunidad_id == self.comunidad_id
        return usuario.id == self.creador_id

    def registrar_adjunto(self, adjunto: Adjunto) -> None:
        self.adjuntos.append(adjunto)
        self.updated_at = _now()
