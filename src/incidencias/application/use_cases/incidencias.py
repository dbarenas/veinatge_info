"""Casos de uso de incidencias.

Regla de la spec: TODO enforcement de permisos ocurre aquí o en el dominio,
nunca solo en el router web.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from incidencias.application.ports import (
    IncidenciaRepository,
    NotificationPort,
    StoragePort,
    UsuarioRepository,
)
from incidencias.domain.entities import Adjunto, Comentario, Incidencia, Usuario
from incidencias.domain.exceptions import (
    AdjuntoInvalido,
    AdjuntoNoEncontrado,
    IncidenciaNoEncontrada,
    PermisoDenegado,
)
from incidencias.domain.value_objects import (
    ESTADOS_VISIBLES_ADMIN,
    Categoria,
    EstadoIncidencia,
    Rol,
    TipoAdjunto,
)

MAX_ADJUNTO_BYTES = 5 * 1024 * 1024  # 5 MB

# Firmas mágicas permitidas (sin depender de libmagic en el servidor pequeño)
_FIRMAS: dict[str, tuple[bytes, ...]] = {
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/webp": (b"RIFF",),
    "application/pdf": (b"%PDF-",),
}
MIME_FOTO = frozenset({"image/jpeg", "image/png", "image/webp"})
MIME_FACTURA = frozenset({"application/pdf", "image/jpeg", "image/png"})


def _detectar_mime(contenido: bytes) -> str | None:
    for mime, firmas in _FIRMAS.items():
        for firma in firmas:
            if contenido.startswith(firma):
                if mime == "image/webp" and contenido[8:12] != b"WEBP":
                    continue
                return mime
    return None


@dataclass
class ReportarIncidencia:
    incidencias: IncidenciaRepository
    notificador: NotificationPort
    usuarios: UsuarioRepository

    def ejecutar(
        self, *, usuario: Usuario, titulo: str, descripcion: str, categoria: Categoria
    ) -> Incidencia:
        if usuario.rol == Rol.ADMIN:
            raise PermisoDenegado("La administración no reporta incidencias")
        if not titulo.strip() or not descripcion.strip():
            raise ValueError("Título y descripción son obligatorios")
        if len(titulo) > 200 or len(descripcion) > 5000:
            raise ValueError("Título o descripción demasiado largos")
        inc = Incidencia.reportar(
            titulo=titulo, descripcion=descripcion, categoria=categoria, creador=usuario
        )
        self.incidencias.save(inc)
        return inc


@dataclass
class ListarIncidencias:
    incidencias: IncidenciaRepository

    def ejecutar(self, *, usuario: Usuario) -> list[Incidencia]:
        if usuario.rol == Rol.ADMIN:
            items = self.incidencias.list_por_estados(ESTADOS_VISIBLES_ADMIN)
        elif usuario.rol == Rol.PRESIDENTE:
            items = self.incidencias.list_por_comunidad(usuario.comunidad_id)
        else:
            items = self.incidencias.list_por_creador(usuario.id)
        return sorted(items, key=lambda i: i.updated_at, reverse=True)


@dataclass
class ObtenerIncidencia:
    incidencias: IncidenciaRepository

    def ejecutar(self, *, usuario: Usuario, incidencia_id: str) -> Incidencia:
        inc = self.incidencias.get(incidencia_id)
        if inc is None:
            raise IncidenciaNoEncontrada(incidencia_id)
        if not inc.visible_para(usuario):
            # Mismo error que "no existe": no filtrar existencia a quien no tiene acceso
            raise IncidenciaNoEncontrada(incidencia_id)
        return inc


@dataclass
class CambiarEstado:
    incidencias: IncidenciaRepository
    usuarios: UsuarioRepository
    notificador: NotificationPort

    def ejecutar(
        self,
        *,
        usuario: Usuario,
        incidencia_id: str,
        nuevo_estado: EstadoIncidencia,
        comentario: str = "",
    ) -> Incidencia:
        inc = ObtenerIncidencia(self.incidencias).ejecutar(
            usuario=usuario, incidencia_id=incidencia_id
        )
        inc.transicionar(nuevo_estado=nuevo_estado, usuario=usuario, comentario=comentario)
        self.incidencias.save(inc)
        creador = self.usuarios.get(inc.creador_id)
        if creador and creador.id != usuario.id:
            self.notificador.notificar(
                destinatario=creador.email,
                asunto=f"[Jardín del Sol] Incidencia «{inc.titulo}»: {inc.estado}",
                cuerpo=(
                    f"Tu incidencia «{inc.titulo}» ha pasado a estado {inc.estado}."
                    + (f"\n\nComentario: {comentario}" if comentario.strip() else "")
                ),
            )
        return inc


@dataclass
class ComentarIncidencia:
    incidencias: IncidenciaRepository

    def ejecutar(
        self, *, usuario: Usuario, incidencia_id: str, texto: str
    ) -> Comentario:
        if not texto.strip():
            raise ValueError("El comentario no puede estar vacío")
        if len(texto) > 2000:
            raise ValueError("Comentario demasiado largo")
        inc = ObtenerIncidencia(self.incidencias).ejecutar(
            usuario=usuario, incidencia_id=incidencia_id
        )
        comentario = inc.comentar(autor=usuario, texto=texto)
        self.incidencias.save(inc)
        return comentario


@dataclass
class AdjuntarArchivo:
    incidencias: IncidenciaRepository
    storage: StoragePort

    def ejecutar(
        self,
        *,
        usuario: Usuario,
        incidencia_id: str,
        tipo: TipoAdjunto,
        nombre_original: str,
        contenido: bytes,
    ) -> Adjunto:
        inc = ObtenerIncidencia(self.incidencias).ejecutar(
            usuario=usuario, incidencia_id=incidencia_id
        )
        if not inc.puede_adjuntar(usuario, tipo):
            raise PermisoDenegado(f"El rol {usuario.rol} no puede adjuntar {tipo}")
        if len(contenido) == 0:
            raise AdjuntoInvalido("Archivo vacío")
        if len(contenido) > MAX_ADJUNTO_BYTES:
            raise AdjuntoInvalido("El archivo supera el límite de 5 MB")
        mime = _detectar_mime(contenido)
        permitidos = MIME_FACTURA if tipo == TipoAdjunto.FACTURA else MIME_FOTO
        if mime is None or mime not in permitidos:
            raise AdjuntoInvalido(
                f"Tipo de archivo no permitido para {tipo} (detectado: {mime})"
            )
        key = str(uuid.uuid4())  # nunca el nombre original
        self.storage.guardar(key, contenido)
        adjunto = Adjunto(
            id=str(uuid.uuid4()),
            incidencia_id=inc.id,
            tipo=tipo,
            nombre_original=nombre_original[:255],
            storage_key=key,
            mime=mime,
            tamano_bytes=len(contenido),
            subido_por=usuario.id,
            timestamp=datetime.now(timezone.utc),
        )
        inc.registrar_adjunto(adjunto)
        self.incidencias.save(inc)
        return adjunto


@dataclass
class DescargarAdjunto:
    incidencias: IncidenciaRepository
    storage: StoragePort

    def ejecutar(
        self, *, usuario: Usuario, incidencia_id: str, adjunto_id: str
    ) -> tuple[Adjunto, bytes]:
        inc = ObtenerIncidencia(self.incidencias).ejecutar(
            usuario=usuario, incidencia_id=incidencia_id
        )
        for adj in inc.adjuntos:
            if adj.id == adjunto_id:
                return adj, self.storage.leer(adj.storage_key)
        raise AdjuntoNoEncontrado(adjunto_id)
