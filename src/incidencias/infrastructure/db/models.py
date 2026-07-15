"""Modelos SQLAlchemy. Solo la infraestructura conoce este mapeo."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class UsuarioModel(Base):
    __tablename__ = "usuarios"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    nombre: Mapped[str] = mapped_column(String(120))
    rol: Mapped[str] = mapped_column(String(20))
    comunidad_id: Mapped[str] = mapped_column(String(64), index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    activo: Mapped[int] = mapped_column(Integer, default=1)


class IncidenciaModel(Base):
    __tablename__ = "incidencias"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    titulo: Mapped[str] = mapped_column(String(200))
    descripcion: Mapped[str] = mapped_column(Text)
    categoria: Mapped[str] = mapped_column(String(30))
    estado: Mapped[str] = mapped_column(String(20), index=True)
    creador_id: Mapped[str] = mapped_column(String(36), index=True)
    comunidad_id: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    historial: Mapped[list["CambioEstadoModel"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="CambioEstadoModel.timestamp"
    )
    comentarios: Mapped[list["ComentarioModel"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="ComentarioModel.timestamp"
    )
    adjuntos: Mapped[list["AdjuntoModel"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="AdjuntoModel.timestamp"
    )


class CambioEstadoModel(Base):
    """Append-only por diseño: la app nunca hace UPDATE/DELETE sobre esta tabla."""

    __tablename__ = "historial_estados"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    incidencia_id: Mapped[str] = mapped_column(
        ForeignKey("incidencias.id"), index=True
    )
    de: Mapped[str | None] = mapped_column(String(20), nullable=True)
    a: Mapped[str] = mapped_column(String(20))
    usuario_id: Mapped[str] = mapped_column(String(36))
    comentario: Mapped[str] = mapped_column(Text, default="")
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ComentarioModel(Base):
    __tablename__ = "comentarios"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    incidencia_id: Mapped[str] = mapped_column(
        ForeignKey("incidencias.id"), index=True
    )
    autor_id: Mapped[str] = mapped_column(String(36))
    autor_nombre: Mapped[str] = mapped_column(String(120))
    autor_rol: Mapped[str] = mapped_column(String(20))
    texto: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AdjuntoModel(Base):
    __tablename__ = "adjuntos"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    incidencia_id: Mapped[str] = mapped_column(
        ForeignKey("incidencias.id"), index=True
    )
    tipo: Mapped[str] = mapped_column(String(10))
    nombre_original: Mapped[str] = mapped_column(String(255))
    storage_key: Mapped[str] = mapped_column(String(36), unique=True)
    mime: Mapped[str] = mapped_column(String(60))
    tamano_bytes: Mapped[int] = mapped_column(Integer)
    subido_por: Mapped[str] = mapped_column(String(36))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
