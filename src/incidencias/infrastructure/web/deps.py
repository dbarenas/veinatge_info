"""Dependencias FastAPI: usuario actual, CSRF, container."""
from fastapi import Depends, HTTPException, Request, status

from incidencias.config.container import Container
from incidencias.domain.entities import Usuario
from incidencias.infrastructure.auth.sessions import COOKIE_NAME


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_sesion(request: Request, c: Container = Depends(get_container)) -> dict | None:
    token = request.cookies.get(COOKIE_NAME)
    return c.sessions.leer(token) if token else None


def usuario_actual(
    request: Request,
    c: Container = Depends(get_container),
    sesion: dict | None = Depends(get_sesion),
) -> Usuario:
    if not sesion:
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER, headers={"Location": "/login"}
        )
    usuario = c.usuarios.get(sesion["uid"])
    if not usuario or not usuario.activo:
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER, headers={"Location": "/login"}
        )
    request.state.csrf = sesion["csrf"]
    return usuario


async def verificar_csrf(request: Request, sesion: dict | None = Depends(get_sesion)):
    """Obligatorio en todo POST autenticado (double-submit vía formulario)."""
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        form = await request.form()
        enviado = form.get("csrf_token", "")
        esperado = (sesion or {}).get("csrf", None)
        if not esperado or enviado != esperado:
            raise HTTPException(status_code=403, detail="CSRF token inválido")
