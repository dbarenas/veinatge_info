"""Login/logout con rate limiting y sesión firmada."""
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from incidencias.config.container import Container
from incidencias.domain.exceptions import CredencialesInvalidas
from incidencias.infrastructure.auth.sessions import COOKIE_NAME
from incidencias.infrastructure.web.deps import get_container

router = APIRouter()


def _templates(request: Request):
    from incidencias.infrastructure.web.app import templates
    return templates


@router.get("/login", response_class=HTMLResponse)
async def login_form(request: Request):
    return _templates(request).TemplateResponse(request, "login.html", {"error": None})


@router.post("/login")
async def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    c: Container = Depends(get_container),
):
    clave_rl = f"{request.client.host if request.client else 'desconocido'}:{email.lower()}"
    if not c.rate_limiter.permitido(clave_rl):
        return _templates(request).TemplateResponse(
            request, "login.html",
            {"error": "Demasiados intentos. Espera unos minutos."}, status_code=429,
        )
    c.rate_limiter.registrar(clave_rl)
    try:
        usuario = c.autenticar.ejecutar(email=email, password=password)
    except CredencialesInvalidas:
        return _templates(request).TemplateResponse(
            request, "login.html",
            {"error": "Email o contraseña incorrectos"}, status_code=401,
        )
    token, _ = c.sessions.crear(usuario.id)
    resp = RedirectResponse("/incidencias", status_code=303)
    resp.set_cookie(
        COOKIE_NAME, token, max_age=c.sessions.max_age_s,
        httponly=True, samesite="lax", secure=request.url.scheme == "https",
    )
    return resp


@router.post("/logout")
async def logout():
    resp = RedirectResponse("/login", status_code=303)
    resp.delete_cookie(COOKIE_NAME)
    return resp
