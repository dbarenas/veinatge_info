"""Spec 01: tres niveles de visualización."""
from incidencias.domain.entities import Incidencia
from incidencias.domain.value_objects import Categoria, EstadoIncidencia as E


def _inc(creador, estado=E.NUEVA):
    inc = Incidencia.reportar(
        titulo="t", descripcion="d", categoria=Categoria.OTROS, creador=creador
    )
    inc.estado = estado
    return inc


def test_vecino_solo_ve_lo_suyo(vecino, otro_vecino):
    inc = _inc(vecino)
    assert inc.visible_para(vecino)
    assert not inc.visible_para(otro_vecino)


def test_presidente_ve_toda_su_comunidad_y_nada_fuera(
    vecino, presidente, presidente_otra_comunidad
):
    inc = _inc(vecino)
    assert inc.visible_para(presidente)
    assert not inc.visible_para(presidente_otra_comunidad)


def test_admin_solo_ve_desde_escalada(vecino, admin):
    assert not _inc(vecino, E.NUEVA).visible_para(admin)
    assert not _inc(vecino, E.VALIDADA).visible_para(admin)
    for estado in (E.ESCALADA, E.EN_GESTION, E.RESUELTA, E.REABIERTA, E.CERRADA):
        assert _inc(vecino, estado).visible_para(admin), estado
