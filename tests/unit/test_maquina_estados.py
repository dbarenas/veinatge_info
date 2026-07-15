"""Spec 01: matriz de transiciones y permisos por rol."""
import pytest

from incidencias.domain.entities import Incidencia
from incidencias.domain.exceptions import PermisoDenegado, TransicionInvalida
from incidencias.domain.value_objects import Categoria, EstadoIncidencia as E, Rol


def _nueva(creador):
    return Incidencia.reportar(
        titulo="Fuga en jardinera", descripcion="Agua en el bloque 3",
        categoria=Categoria.FONTANERIA, creador=creador,
    )


def test_reportar_crea_en_estado_nueva_con_historial(vecino):
    inc = _nueva(vecino)
    assert inc.estado == E.NUEVA
    assert len(inc.historial) == 1
    assert inc.historial[0].a == E.NUEVA
    assert inc.comunidad_id == vecino.comunidad_id


def test_flujo_completo_feliz(vecino, presidente, admin):
    inc = _nueva(vecino)
    inc.transicionar(nuevo_estado=E.VALIDADA, usuario=presidente)
    inc.transicionar(nuevo_estado=E.ESCALADA, usuario=presidente)
    inc.transicionar(nuevo_estado=E.EN_GESTION, usuario=admin)
    inc.transicionar(nuevo_estado=E.RESUELTA, usuario=admin, comentario="Reparado")
    inc.transicionar(nuevo_estado=E.CERRADA, usuario=admin)
    assert inc.estado == E.CERRADA
    assert [h.a for h in inc.historial] == [
        E.NUEVA, E.VALIDADA, E.ESCALADA, E.EN_GESTION, E.RESUELTA, E.CERRADA
    ]


def test_vecino_no_puede_validar_su_propia_incidencia(vecino):
    inc = _nueva(vecino)
    with pytest.raises(PermisoDenegado):
        inc.transicionar(nuevo_estado=E.VALIDADA, usuario=vecino)


def test_presidente_no_puede_iniciar_gestion(vecino, presidente):
    inc = _nueva(vecino)
    inc.transicionar(nuevo_estado=E.VALIDADA, usuario=presidente)
    inc.transicionar(nuevo_estado=E.ESCALADA, usuario=presidente)
    with pytest.raises(PermisoDenegado):
        inc.transicionar(nuevo_estado=E.EN_GESTION, usuario=presidente)


def test_transicion_inexistente(vecino, admin):
    inc = _nueva(vecino)
    with pytest.raises(TransicionInvalida):
        inc.transicionar(nuevo_estado=E.CERRADA, usuario=admin)


def test_presidente_de_otra_comunidad_no_actua(vecino, presidente_otra_comunidad):
    inc = _nueva(vecino)
    with pytest.raises(PermisoDenegado):
        inc.transicionar(nuevo_estado=E.VALIDADA, usuario=presidente_otra_comunidad)


def test_vecino_puede_reabrir_solo_lo_suyo(vecino, otro_vecino, presidente, admin):
    inc = _nueva(vecino)
    inc.transicionar(nuevo_estado=E.VALIDADA, usuario=presidente)
    inc.transicionar(nuevo_estado=E.ESCALADA, usuario=presidente)
    inc.transicionar(nuevo_estado=E.EN_GESTION, usuario=admin)
    inc.transicionar(nuevo_estado=E.RESUELTA, usuario=admin)
    with pytest.raises(PermisoDenegado):
        inc.transicionar(nuevo_estado=E.REABIERTA, usuario=otro_vecino)
    inc.transicionar(nuevo_estado=E.REABIERTA, usuario=vecino, comentario="Sigue goteando")
    assert inc.estado == E.REABIERTA


def test_presidente_puede_rechazar(vecino, presidente):
    inc = _nueva(vecino)
    inc.transicionar(nuevo_estado=E.RECHAZADA, usuario=presidente, comentario="Duplicada")
    assert inc.estado == E.RECHAZADA
