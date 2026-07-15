"""Aplicación FastAPI: middleware de seguridad + routers + errores de dominio."""
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from incidencias.config.container import Container, construir_container
from incidencias.config.settings import Settings, settings as default_settings
from incidencias.domain.exceptions import (
    AdjuntoInvalido,
    DomainError,
    IncidenciaNoEncontrada,
    PermisoDenegado,
    TransicionInvalida,
)

BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=BASE_DIR / "templates")

CSP = (
    "default-src 'self'; img-src 'self' data:; style-src 'self'; "
    "script-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
)


def crear_app(settings: Settings | None = None, container: Container | None = None) -> FastAPI:
    settings = settings or default_settings
    app = FastAPI(title="Incidencias Jardín del Sol", docs_url=None, redoc_url=None)
    app.state.container = container or construir_container(settings)
    app.state.settings = settings

    app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        resp = await call_next(request)
        resp.headers["Content-Security-Policy"] = CSP
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "same-origin"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return resp

    @app.exception_handler(IncidenciaNoEncontrada)
    async def _404(request: Request, exc):
        return templates.TemplateResponse(
            request, "error.html", {"mensaje": "Incidencia no encontrada"}, status_code=404
        )

    @app.exception_handler(PermisoDenegado)
    async def _403(request: Request, exc):
        return templates.TemplateResponse(
            request, "error.html", {"mensaje": "No tienes permiso para esta acción"}, status_code=403
        )

    @app.exception_handler(TransicionInvalida)
    @app.exception_handler(AdjuntoInvalido)
    async def _400(request: Request, exc: DomainError):
        return templates.TemplateResponse(
            request, "error.html", {"mensaje": str(exc)}, status_code=400
        )

    from .routers import auth as auth_router
    from .routers import incidencias as inc_router

    app.include_router(auth_router.router)
    app.include_router(inc_router.router)

    @app.get("/", include_in_schema=False)
    async def raiz():
        return RedirectResponse("/incidencias", status_code=303)

    @app.get("/salud", include_in_schema=False)
    async def salud():
        return {"estado": "ok"}

    return app
