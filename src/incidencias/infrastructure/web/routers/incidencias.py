"""Rutas de incidencias. Los permisos NO se validan aquí: viven en dominio/casos de uso.

El router solo traduce HTTP ↔ casos de uso.
"""
from fastapi import APIRouter, Depends, Form, Request, Response, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse

from incidencias.application.use_cases.incidencias import MAX_ADJUNTO_BYTES
from incidencias.config.container import Container
from incidencias.domain.entities import Usuario
from incidencias.domain.exceptions import AdjuntoInvalido
from incidencias.domain.value_objects import (
    Categoria,
    EstadoIncidencia,
    Rol,
    TipoAdjunto,
    transiciones_disponibles,
)
from incidencias.infrastructure.web.deps import (
    get_container,
    usuario_actual,
    verificar_csrf,
)

router = APIRouter(prefix="/incidencias")

ETIQUETAS_ESTADO = {
    EstadoIncidencia.NUEVA: "Nueva",
    EstadoIncidencia.VALIDADA: "Validada",
    EstadoIncidencia.RECHAZADA: "Rechazada",
    EstadoIncidencia.ESCALADA: "Escalada a administración",
    EstadoIncidencia.EN_GESTION: "En gestión",
    EstadoIncidencia.RESUELTA: "Resuelta",
    EstadoIncidencia.REABIERTA: "Reabierta",
    EstadoIncidencia.CERRADA: "Cerrada",
}
ETIQUETAS_ACCION = {
    EstadoIncidencia.VALIDADA: "Validar",
    EstadoIncidencia.RECHAZADA: "Rechazar",
    EstadoIncidencia.ESCALADA: "Escalar a administración",
    EstadoIncidencia.EN_GESTION: "Iniciar gestión",
    EstadoIncidencia.RESUELTA: "Marcar resuelta",
    EstadoIncidencia.REABIERTA: "Reabrir",
    EstadoIncidencia.CERRADA: "Cerrar",
}


def _templates(request: Request):
    from incidencias.infrastructure.web.app import templates
    return templates


def _ctx_detalle(inc, usuario: Usuario):
    acciones = [
        (destino, ETIQUETAS_ACCION[destino])
        for destino in transiciones_disponibles(inc.estado, usuario.rol)
        # regla extra del dominio replicada solo para NO pintar botones inútiles;
        # el enforcement real sigue en Incidencia.transicionar
        if not (usuario.rol == Rol.VECINO and usuario.id != inc.creador_id)
    ]
    return {
        "inc": inc,
        "usuario": usuario,
        "acciones": acciones,
        "etiquetas": ETIQUETAS_ESTADO,
        "puede_foto": inc.puede_adjuntar(usuario, TipoAdjunto.FOTO),
        "puede_factura": inc.puede_adjuntar(usuario, TipoAdjunto.FACTURA),
        "Rol": Rol,
    }


@router.get("", response_class=HTMLResponse)
async def listar(
    request: Request,
    usuario: Usuario = Depends(usuario_actual),
    c: Container = Depends(get_container),
):
    items = c.listar.ejecutar(usuario=usuario)
    return _templates(request).TemplateResponse(
        request, "lista.html",
        {
            "items": items, "usuario": usuario, "etiquetas": ETIQUETAS_ESTADO,
            "categorias": list(Categoria), "Rol": Rol,
        },
    )


@router.get("/nueva", response_class=HTMLResponse)
async def nueva_form(
    request: Request, usuario: Usuario = Depends(usuario_actual)
):
    return _templates(request).TemplateResponse(
        request, "nueva.html",
        {"usuario": usuario, "categorias": list(Categoria), "Rol": Rol},
    )


@router.post("", dependencies=[Depends(verificar_csrf)])
async def crear(
    request: Request,
    titulo: str = Form(...),
    descripcion: str = Form(...),
    categoria: Categoria = Form(...),
    usuario: Usuario = Depends(usuario_actual),
    c: Container = Depends(get_container),
):
    inc = c.reportar.ejecutar(
        usuario=usuario, titulo=titulo, descripcion=descripcion, categoria=categoria
    )
    return RedirectResponse(f"/incidencias/{inc.id}", status_code=303)


@router.get("/{incidencia_id}", response_class=HTMLResponse)
async def detalle(
    request: Request,
    incidencia_id: str,
    usuario: Usuario = Depends(usuario_actual),
    c: Container = Depends(get_container),
):
    inc = c.obtener.ejecutar(usuario=usuario, incidencia_id=incidencia_id)
    return _templates(request).TemplateResponse(
        request, "detalle.html", _ctx_detalle(inc, usuario)
    )


@router.post("/{incidencia_id}/transicion", dependencies=[Depends(verificar_csrf)])
async def transicion(
    request: Request,
    incidencia_id: str,
    nuevo_estado: EstadoIncidencia = Form(...),
    comentario: str = Form(""),
    usuario: Usuario = Depends(usuario_actual),
    c: Container = Depends(get_container),
):
    inc = c.cambiar_estado.ejecutar(
        usuario=usuario, incidencia_id=incidencia_id,
        nuevo_estado=nuevo_estado, comentario=comentario,
    )
    if request.headers.get("HX-Request"):
        return _templates(request).TemplateResponse(
            request, "_panel_incidencia.html", _ctx_detalle(inc, usuario)
        )
    return RedirectResponse(f"/incidencias/{inc.id}", status_code=303)


@router.post("/{incidencia_id}/comentarios", dependencies=[Depends(verificar_csrf)])
async def comentar(
    request: Request,
    incidencia_id: str,
    texto: str = Form(...),
    usuario: Usuario = Depends(usuario_actual),
    c: Container = Depends(get_container),
):
    c.comentar.ejecutar(usuario=usuario, incidencia_id=incidencia_id, texto=texto)
    inc = c.obtener.ejecutar(usuario=usuario, incidencia_id=incidencia_id)
    if request.headers.get("HX-Request"):
        return _templates(request).TemplateResponse(
            request, "_panel_incidencia.html", _ctx_detalle(inc, usuario)
        )
    return RedirectResponse(f"/incidencias/{inc.id}", status_code=303)


@router.post("/{incidencia_id}/adjuntos", dependencies=[Depends(verificar_csrf)])
async def adjuntar(
    request: Request,
    incidencia_id: str,
    tipo: TipoAdjunto = Form(...),
    archivo: UploadFile = None,
    usuario: Usuario = Depends(usuario_actual),
    c: Container = Depends(get_container),
):
    if archivo is None or not archivo.filename:
        raise AdjuntoInvalido("No se ha seleccionado ningún archivo")
    contenido = await archivo.read(MAX_ADJUNTO_BYTES + 1)  # corta lecturas gigantes
    c.adjuntar.ejecutar(
        usuario=usuario, incidencia_id=incidencia_id, tipo=tipo,
        nombre_original=archivo.filename, contenido=contenido,
    )
    inc = c.obtener.ejecutar(usuario=usuario, incidencia_id=incidencia_id)
    if request.headers.get("HX-Request"):
        return _templates(request).TemplateResponse(
            request, "_panel_incidencia.html", _ctx_detalle(inc, usuario)
        )
    return RedirectResponse(f"/incidencias/{inc.id}", status_code=303)


@router.get("/{incidencia_id}/adjuntos/{adjunto_id}")
async def descargar(
    incidencia_id: str,
    adjunto_id: str,
    usuario: Usuario = Depends(usuario_actual),
    c: Container = Depends(get_container),
):
    adj, contenido = c.descargar_adjunto.ejecutar(
        usuario=usuario, incidencia_id=incidencia_id, adjunto_id=adjunto_id
    )
    return Response(
        content=contenido,
        media_type=adj.mime,
        headers={
            # attachment + nombre saneado: nunca render inline de contenido subido
            "Content-Disposition": f'attachment; filename="adjunto-{adj.id[:8]}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
