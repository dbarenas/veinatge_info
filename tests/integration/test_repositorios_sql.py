"""Los adaptadores SQL cumplen el contrato del puerto (SQLite en memoria)."""
import pytest

from incidencias.domain.entities import Incidencia
from incidencias.domain.value_objects import (
    Categoria,
    EstadoIncidencia as E,
    Rol,
    TipoAdjunto,
)
from incidencias.infrastructure.db.repositories import (
    SqlIncidenciaRepository,
    SqlUsuarioRepository,
)
from incidencias.infrastructure.db.session import crear_engine, crear_session_factory


@pytest.fixture
def sf():
    return crear_session_factory(crear_engine(":memory:"))


def test_usuario_roundtrip(sf, vecino):
    repo = SqlUsuarioRepository(sf)
    repo.save(vecino)
    leido = repo.get(vecino.id)
    assert leido == vecino
    assert repo.get_por_email(vecino.email).id == vecino.id
    assert repo.get("no-existe") is None


def test_incidencia_roundtrip_completo(sf, vecino, presidente, admin):
    repo = SqlIncidenciaRepository(sf)
    inc = Incidencia.reportar(
        titulo="Riego roto", descripcion="Aspersor zona sur",
        categoria=Categoria.JARDINERIA, creador=vecino,
    )
    repo.save(inc)
    inc = repo.get(inc.id)
    inc.transicionar(nuevo_estado=E.VALIDADA, usuario=presidente, comentario="Visto")
    inc.comentar(autor=presidente, texto="Aviso a Eco Jardín")
    repo.save(inc)

    leido = repo.get(inc.id)
    assert leido.estado == E.VALIDADA
    assert [h.a for h in leido.historial] == [E.NUEVA, E.VALIDADA]
    assert leido.comentarios[0].texto == "Aviso a Eco Jardín"
    assert leido.comentarios[0].autor_rol == Rol.PRESIDENTE


def test_listados(sf, vecino, otro_vecino):
    repo = SqlIncidenciaRepository(sf)
    a = Incidencia.reportar(titulo="a", descripcion="d", categoria=Categoria.OTROS, creador=vecino)
    b = Incidencia.reportar(titulo="b", descripcion="d", categoria=Categoria.OTROS, creador=otro_vecino)
    repo.save(a); repo.save(b)
    assert {i.id for i in repo.list_por_creador(vecino.id)} == {a.id}
    assert {i.id for i in repo.list_por_comunidad(vecino.comunidad_id)} == {a.id, b.id}
    assert repo.list_por_estados(frozenset({E.ESCALADA})) == []
    assert {i.id for i in repo.list_por_estados(frozenset({E.NUEVA}))} == {a.id, b.id}


def test_historial_es_append_only(sf, vecino, presidente):
    """Guardar dos veces no duplica registros de historial."""
    repo = SqlIncidenciaRepository(sf)
    inc = Incidencia.reportar(titulo="x", descripcion="d", categoria=Categoria.OTROS, creador=vecino)
    repo.save(inc)
    repo.save(repo.get(inc.id))
    assert len(repo.get(inc.id).historial) == 1
