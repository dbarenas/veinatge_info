"""Adaptadores de repositorio SQLAlchemy que implementan los puertos."""
from __future__ import annotations

from datetime import timezone

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from incidencias.application.ports import IncidenciaRepository, UsuarioRepository
from incidencias.domain.entities import (
    Adjunto,
    CambioEstado,
    Comentario,
    Incidencia,
    Usuario,
)
from incidencias.domain.value_objects import (
    Categoria,
    EstadoIncidencia,
    Rol,
    TipoAdjunto,
)

from .models import (
    AdjuntoModel,
    CambioEstadoModel,
    ComentarioModel,
    IncidenciaModel,
    UsuarioModel,
)


def _utc(dt):
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


class SqlUsuarioRepository(UsuarioRepository):
    def __init__(self, session_factory: sessionmaker):
        self._sf = session_factory

    @staticmethod
    def _to_entity(m: UsuarioModel) -> Usuario:
        return Usuario(
            id=m.id, email=m.email, nombre=m.nombre, rol=Rol(m.rol),
            comunidad_id=m.comunidad_id, password_hash=m.password_hash,
            activo=bool(m.activo),
        )

    def get(self, usuario_id: str) -> Usuario | None:
        with self._sf() as s:
            m = s.get(UsuarioModel, usuario_id)
            return self._to_entity(m) if m else None

    def get_por_email(self, email: str) -> Usuario | None:
        with self._sf() as s:
            m = s.scalar(select(UsuarioModel).where(UsuarioModel.email == email))
            return self._to_entity(m) if m else None

    def save(self, u: Usuario) -> None:
        with self._sf() as s:
            s.merge(UsuarioModel(
                id=u.id, email=u.email, nombre=u.nombre, rol=u.rol.value,
                comunidad_id=u.comunidad_id, password_hash=u.password_hash,
                activo=1 if u.activo else 0,
            ))
            s.commit()


class SqlIncidenciaRepository(IncidenciaRepository):
    def __init__(self, session_factory: sessionmaker):
        self._sf = session_factory

    # ---------- mapeo ----------
    @staticmethod
    def _to_entity(m: IncidenciaModel) -> Incidencia:
        return Incidencia(
            id=m.id, titulo=m.titulo, descripcion=m.descripcion,
            categoria=Categoria(m.categoria), estado=EstadoIncidencia(m.estado),
            creador_id=m.creador_id, comunidad_id=m.comunidad_id,
            created_at=_utc(m.created_at), updated_at=_utc(m.updated_at),
            historial=[
                CambioEstado(
                    id=h.id, incidencia_id=h.incidencia_id,
                    de=EstadoIncidencia(h.de) if h.de else None,
                    a=EstadoIncidencia(h.a), usuario_id=h.usuario_id,
                    comentario=h.comentario, timestamp=_utc(h.timestamp),
                ) for h in m.historial
            ],
            comentarios=[
                Comentario(
                    id=c.id, incidencia_id=c.incidencia_id, autor_id=c.autor_id,
                    autor_nombre=c.autor_nombre, autor_rol=Rol(c.autor_rol),
                    texto=c.texto, timestamp=_utc(c.timestamp),
                ) for c in m.comentarios
            ],
            adjuntos=[
                Adjunto(
                    id=a.id, incidencia_id=a.incidencia_id, tipo=TipoAdjunto(a.tipo),
                    nombre_original=a.nombre_original, storage_key=a.storage_key,
                    mime=a.mime, tamano_bytes=a.tamano_bytes,
                    subido_por=a.subido_por, timestamp=_utc(a.timestamp),
                ) for a in m.adjuntos
            ],
        )

    def get(self, incidencia_id: str) -> Incidencia | None:
        with self._sf() as s:
            m = s.get(IncidenciaModel, incidencia_id)
            return self._to_entity(m) if m else None

    def save(self, inc: Incidencia) -> None:
        with self._sf() as s:
            m = s.get(IncidenciaModel, inc.id)
            if m is None:
                m = IncidenciaModel(id=inc.id, created_at=inc.created_at)
                s.add(m)
            m.titulo = inc.titulo
            m.descripcion = inc.descripcion
            m.categoria = inc.categoria.value
            m.estado = inc.estado.value
            m.creador_id = inc.creador_id
            m.comunidad_id = inc.comunidad_id
            m.updated_at = inc.updated_at
            existentes_h = {h.id for h in m.historial}
            for h in inc.historial:  # append-only: solo inserciones
                if h.id not in existentes_h:
                    m.historial.append(CambioEstadoModel(
                        id=h.id, incidencia_id=inc.id,
                        de=h.de.value if h.de else None, a=h.a.value,
                        usuario_id=h.usuario_id, comentario=h.comentario,
                        timestamp=h.timestamp,
                    ))
            existentes_c = {c.id for c in m.comentarios}
            for c in inc.comentarios:
                if c.id not in existentes_c:
                    m.comentarios.append(ComentarioModel(
                        id=c.id, incidencia_id=inc.id, autor_id=c.autor_id,
                        autor_nombre=c.autor_nombre, autor_rol=c.autor_rol.value,
                        texto=c.texto, timestamp=c.timestamp,
                    ))
            existentes_a = {a.id for a in m.adjuntos}
            for a in inc.adjuntos:
                if a.id not in existentes_a:
                    m.adjuntos.append(AdjuntoModel(
                        id=a.id, incidencia_id=inc.id, tipo=a.tipo.value,
                        nombre_original=a.nombre_original, storage_key=a.storage_key,
                        mime=a.mime, tamano_bytes=a.tamano_bytes,
                        subido_por=a.subido_por, timestamp=a.timestamp,
                    ))
            s.commit()

    def _query(self, s, where) -> list[Incidencia]:
        ms = s.scalars(select(IncidenciaModel).where(where)).all()
        return [self._to_entity(m) for m in ms]

    def list_por_creador(self, creador_id: str) -> list[Incidencia]:
        with self._sf() as s:
            return self._query(s, IncidenciaModel.creador_id == creador_id)

    def list_por_comunidad(self, comunidad_id: str) -> list[Incidencia]:
        with self._sf() as s:
            return self._query(s, IncidenciaModel.comunidad_id == comunidad_id)

    def list_por_estados(self, estados) -> list[Incidencia]:
        with self._sf() as s:
            return self._query(
                s, IncidenciaModel.estado.in_([e.value for e in estados])
            )
