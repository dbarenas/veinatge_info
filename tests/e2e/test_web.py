"""E2E: flujo completo por HTTP con TestClient (app real + fakes de infraestructura pesada)."""
import re

import pytest
from fastapi.testclient import TestClient

from incidencias.config.container import Container
from incidencias.config.settings import Settings
from incidencias.infrastructure.auth.rate_limit import RateLimiter
from incidencias.infrastructure.auth.sessions import SessionManager
from incidencias.infrastructure.web.app import crear_app
from tests.conftest import (
    PDF_MINIMO,
    PNG_MINIMO,
    FakeHasher,
    FakeIncidenciaRepo,
    FakeNotifier,
    FakeStorage,
    FakeUsuarioRepo,
)


@pytest.fixture
def entorno(vecino, presidente, admin):
    usuarios = FakeUsuarioRepo()
    for u in (vecino, presidente, admin):
        u.password_hash = "hash::secreta"
        usuarios.save(u)
    container = Container(
        usuarios=usuarios,
        incidencias=FakeIncidenciaRepo(),
        storage=FakeStorage(),
        notificador=FakeNotifier(),
        hasher=FakeHasher(),
        sessions=SessionManager("clave-test", 3600),
        rate_limiter=RateLimiter(5, 300),
    )
    app = crear_app(Settings(secret_key="clave-test"), container)
    return app, container


def _login(app, email):
    cliente = TestClient(app)
    r = cliente.post(
        "/login",
        data={"email": email, "password": "secreta"},
        follow_redirects=False,
    )
    assert r.status_code == 303, r.text
    return cliente


def _csrf(cliente, url):
    html = cliente.get(url).text
    m = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert m, "CSRF token no encontrado en " + url
    return m.group(1)


def test_sin_sesion_redirige_a_login(entorno):
    app, _ = entorno
    r = TestClient(app).get("/incidencias", follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"] == "/login"


def test_login_incorrecto(entorno):
    app, _ = entorno
    r = TestClient(app).post("/login", data={"email": "x@x.com", "password": "mala"})
    assert r.status_code == 401


def test_rate_limit_login(entorno):
    app, _ = entorno
    cliente = TestClient(app)
    for _ in range(5):
        cliente.post("/login", data={"email": "x@x.com", "password": "mala"})
    r = cliente.post("/login", data={"email": "x@x.com", "password": "mala"})
    assert r.status_code == 429


def test_post_sin_csrf_es_403(entorno, vecino):
    app, _ = entorno
    cliente = _login(app, vecino.email)
    r = cliente.post(
        "/incidencias",
        data={"titulo": "t", "descripcion": "d", "categoria": "OTROS"},
        follow_redirects=False,
    )
    assert r.status_code == 403


def test_cabeceras_de_seguridad(entorno):
    app, _ = entorno
    r = TestClient(app).get("/login")
    assert "Content-Security-Policy" in r.headers
    assert r.headers["X-Frame-Options"] == "DENY"
    assert r.headers["X-Content-Type-Options"] == "nosniff"


def test_flujo_completo_tres_roles(entorno, vecino, presidente, admin):
    app, container = entorno

    # 1) Vecino reporta
    cv = _login(app, vecino.email)
    csrf = _csrf(cv, "/incidencias/nueva")
    r = cv.post(
        "/incidencias",
        data={
            "titulo": "Fuga en jardinera bloque 3",
            "descripcion": "Sale agua continuamente",
            "categoria": "FONTANERIA",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    inc_id = r.headers["location"].split("/")[-1]

    # y adjunta foto
    csrf = _csrf(cv, f"/incidencias/{inc_id}")
    r = cv.post(
        f"/incidencias/{inc_id}/adjuntos",
        data={"tipo": "FOTO", "csrf_token": csrf},
        files={"archivo": ("fuga.png", PNG_MINIMO, "image/png")},
        follow_redirects=False,
    )
    assert r.status_code == 303

    # 2) Presidente valida y escala
    cp = _login(app, presidente.email)
    csrf = _csrf(cp, f"/incidencias/{inc_id}")
    for estado in ("VALIDADA", "ESCALADA"):
        r = cp.post(
            f"/incidencias/{inc_id}/transicion",
            data={"nuevo_estado": estado, "comentario": "", "csrf_token": csrf},
            follow_redirects=False,
        )
        assert r.status_code == 303, r.text

    # 3) Admin gestiona, comenta feedback, adjunta factura y resuelve
    ca = _login(app, admin.email)
    lista = ca.get("/incidencias").text
    assert "Fuga en jardinera" in lista
    csrf = _csrf(ca, f"/incidencias/{inc_id}")
    ca.post(
        f"/incidencias/{inc_id}/transicion",
        data={"nuevo_estado": "EN_GESTION", "comentario": "Aviso a fontanero", "csrf_token": csrf},
    )
    ca.post(
        f"/incidencias/{inc_id}/comentarios",
        data={"texto": "Presupuesto aceptado, intervención el jueves", "csrf_token": csrf},
    )
    r = ca.post(
        f"/incidencias/{inc_id}/adjuntos",
        data={"tipo": "FACTURA", "csrf_token": csrf},
        files={"archivo": ("factura.pdf", PDF_MINIMO, "application/pdf")},
        follow_redirects=False,
    )
    assert r.status_code == 303
    ca.post(
        f"/incidencias/{inc_id}/transicion",
        data={"nuevo_estado": "RESUELTA", "comentario": "Reparado", "csrf_token": csrf},
    )

    # 4) El vecino ve el feedback y la factura, y descarga el adjunto
    detalle = cv.get(f"/incidencias/{inc_id}").text
    assert "Presupuesto aceptado" in detalle
    assert "factura.pdf" in detalle
    inc = container.incidencias.get(inc_id)
    foto = next(a for a in inc.adjuntos if a.tipo.value == "FOTO")
    r = cv.get(f"/incidencias/{inc_id}/adjuntos/{foto.id}")
    assert r.status_code == 200
    assert r.headers["content-disposition"].startswith("attachment")

    # y se notificó al vecino en cada transición hecha por otros
    assert len(container.notificador.enviadas) >= 3


def test_otro_vecino_no_ve_incidencia_ajena(entorno, vecino, otro_vecino, presidente):
    app, container = entorno
    container.usuarios.save(otro_vecino)
    cv = _login(app, vecino.email)
    csrf = _csrf(cv, "/incidencias/nueva")
    r = cv.post(
        "/incidencias",
        data={"titulo": "Privada", "descripcion": "d", "categoria": "OTROS", "csrf_token": csrf},
        follow_redirects=False,
    )
    inc_id = r.headers["location"].split("/")[-1]
    otro = _login(app, otro_vecino.email)
    assert otro.get(f"/incidencias/{inc_id}").status_code == 404
    assert "Privada" not in otro.get("/incidencias").text
