"""Casos de uso con puertos fake in-memory."""
import pytest

from incidencias.application.use_cases.auth import Autenticar
from incidencias.application.use_cases.incidencias import (
    AdjuntarArchivo,
    CambiarEstado,
    ComentarIncidencia,
    DescargarAdjunto,
    ListarIncidencias,
    ObtenerIncidencia,
    ReportarIncidencia,
)
from incidencias.domain.exceptions import (
    AdjuntoInvalido,
    CredencialesInvalidas,
    IncidenciaNoEncontrada,
    PermisoDenegado,
)
from incidencias.domain.value_objects import Categoria, EstadoIncidencia as E, TipoAdjunto
from tests.conftest import PDF_MINIMO, PNG_MINIMO, FakeHasher


def _reportar(repo, notifier, usuarios, usuario, **kw):
    return ReportarIncidencia(repo, notifier, usuarios).ejecutar(
        usuario=usuario,
        titulo=kw.get("titulo", "Farola fundida"),
        descripcion=kw.get("descripcion", "La farola del acceso norte no enciende"),
        categoria=kw.get("categoria", Categoria.ELECTRICIDAD),
    )


def test_admin_no_reporta(incidencias_repo, notifier, usuarios_repo, admin):
    with pytest.raises(PermisoDenegado):
        _reportar(incidencias_repo, notifier, usuarios_repo, admin)


def test_reportar_valida_campos(incidencias_repo, notifier, usuarios_repo, vecino):
    with pytest.raises(ValueError):
        _reportar(incidencias_repo, notifier, usuarios_repo, vecino, titulo="   ")


def test_listar_por_rol(incidencias_repo, notifier, usuarios_repo, vecino, otro_vecino, presidente, admin):
    i1 = _reportar(incidencias_repo, notifier, usuarios_repo, vecino)
    i2 = _reportar(incidencias_repo, notifier, usuarios_repo, otro_vecino)
    listar = ListarIncidencias(incidencias_repo)
    assert {i.id for i in listar.ejecutar(usuario=vecino)} == {i1.id}
    assert {i.id for i in listar.ejecutar(usuario=presidente)} == {i1.id, i2.id}
    assert listar.ejecutar(usuario=admin) == []  # nada escalado aún
    CambiarEstado(incidencias_repo, usuarios_repo, notifier).ejecutar(
        usuario=presidente, incidencia_id=i1.id, nuevo_estado=E.VALIDADA
    )
    CambiarEstado(incidencias_repo, usuarios_repo, notifier).ejecutar(
        usuario=presidente, incidencia_id=i1.id, nuevo_estado=E.ESCALADA
    )
    assert {i.id for i in listar.ejecutar(usuario=admin)} == {i1.id}


def test_obtener_oculta_existencia_sin_permiso(
    incidencias_repo, notifier, usuarios_repo, vecino, otro_vecino
):
    inc = _reportar(incidencias_repo, notifier, usuarios_repo, vecino)
    with pytest.raises(IncidenciaNoEncontrada):
        ObtenerIncidencia(incidencias_repo).ejecutar(
            usuario=otro_vecino, incidencia_id=inc.id
        )


def test_cambiar_estado_notifica_al_creador(
    incidencias_repo, notifier, usuarios_repo, vecino, presidente
):
    inc = _reportar(incidencias_repo, notifier, usuarios_repo, vecino)
    CambiarEstado(incidencias_repo, usuarios_repo, notifier).ejecutar(
        usuario=presidente, incidencia_id=inc.id,
        nuevo_estado=E.VALIDADA, comentario="Confirmado in situ",
    )
    assert len(notifier.enviadas) == 1
    assert notifier.enviadas[0]["a"] == vecino.email
    assert "VALIDADA" in notifier.enviadas[0]["asunto"]


def test_comentar_requiere_visibilidad(
    incidencias_repo, notifier, usuarios_repo, vecino, otro_vecino
):
    inc = _reportar(incidencias_repo, notifier, usuarios_repo, vecino)
    with pytest.raises(IncidenciaNoEncontrada):
        ComentarIncidencia(incidencias_repo).ejecutar(
            usuario=otro_vecino, incidencia_id=inc.id, texto="hola"
        )
    c = ComentarIncidencia(incidencias_repo).ejecutar(
        usuario=vecino, incidencia_id=inc.id, texto="¿Alguna novedad?"
    )
    assert c.autor_id == vecino.id
    assert incidencias_repo.get(inc.id).comentarios[0].texto == "¿Alguna novedad?"


def _escalar(incidencias_repo, usuarios_repo, notifier, inc, presidente, admin):
    cambiar = CambiarEstado(incidencias_repo, usuarios_repo, notifier)
    cambiar.ejecutar(usuario=presidente, incidencia_id=inc.id, nuevo_estado=E.VALIDADA)
    cambiar.ejecutar(usuario=presidente, incidencia_id=inc.id, nuevo_estado=E.ESCALADA)
    cambiar.ejecutar(usuario=admin, incidencia_id=inc.id, nuevo_estado=E.EN_GESTION)


class TestAdjuntos:
    def test_vecino_sube_foto_valida(
        self, incidencias_repo, storage, notifier, usuarios_repo, vecino
    ):
        inc = _reportar(incidencias_repo, notifier, usuarios_repo, vecino)
        adj = AdjuntarArchivo(incidencias_repo, storage).ejecutar(
            usuario=vecino, incidencia_id=inc.id, tipo=TipoAdjunto.FOTO,
            nombre_original="fuga.png", contenido=PNG_MINIMO,
        )
        assert adj.mime == "image/png"
        assert adj.storage_key != "fuga.png"  # renombrado a UUID
        assert storage.data[adj.storage_key] == PNG_MINIMO

    def test_extension_no_engana_al_detector(
        self, incidencias_repo, storage, notifier, usuarios_repo, vecino
    ):
        inc = _reportar(incidencias_repo, notifier, usuarios_repo, vecino)
        with pytest.raises(AdjuntoInvalido):
            AdjuntarArchivo(incidencias_repo, storage).ejecutar(
                usuario=vecino, incidencia_id=inc.id, tipo=TipoAdjunto.FOTO,
                nombre_original="malicioso.png",
                contenido=b"<script>alert(1)</script>",
            )

    def test_solo_admin_adjunta_factura(
        self, incidencias_repo, storage, notifier, usuarios_repo,
        vecino, presidente, admin,
    ):
        inc = _reportar(incidencias_repo, notifier, usuarios_repo, vecino)
        _escalar(incidencias_repo, usuarios_repo, notifier, inc, presidente, admin)
        adjuntar = AdjuntarArchivo(incidencias_repo, storage)
        with pytest.raises(PermisoDenegado):
            adjuntar.ejecutar(
                usuario=presidente, incidencia_id=inc.id, tipo=TipoAdjunto.FACTURA,
                nombre_original="factura.pdf", contenido=PDF_MINIMO,
            )
        adj = adjuntar.ejecutar(
            usuario=admin, incidencia_id=inc.id, tipo=TipoAdjunto.FACTURA,
            nombre_original="factura.pdf", contenido=PDF_MINIMO,
        )
        assert adj.mime == "application/pdf"

    def test_limite_de_tamano(
        self, incidencias_repo, storage, notifier, usuarios_repo, vecino
    ):
        inc = _reportar(incidencias_repo, notifier, usuarios_repo, vecino)
        grande = PNG_MINIMO + b"\x00" * (5 * 1024 * 1024)
        with pytest.raises(AdjuntoInvalido):
            AdjuntarArchivo(incidencias_repo, storage).ejecutar(
                usuario=vecino, incidencia_id=inc.id, tipo=TipoAdjunto.FOTO,
                nombre_original="grande.png", contenido=grande,
            )

    def test_descarga_respeta_visibilidad(
        self, incidencias_repo, storage, notifier, usuarios_repo, vecino, otro_vecino
    ):
        inc = _reportar(incidencias_repo, notifier, usuarios_repo, vecino)
        adj = AdjuntarArchivo(incidencias_repo, storage).ejecutar(
            usuario=vecino, incidencia_id=inc.id, tipo=TipoAdjunto.FOTO,
            nombre_original="a.png", contenido=PNG_MINIMO,
        )
        with pytest.raises(IncidenciaNoEncontrada):
            DescargarAdjunto(incidencias_repo, storage).ejecutar(
                usuario=otro_vecino, incidencia_id=inc.id, adjunto_id=adj.id
            )
        adj2, datos = DescargarAdjunto(incidencias_repo, storage).ejecutar(
            usuario=vecino, incidencia_id=inc.id, adjunto_id=adj.id
        )
        assert datos == PNG_MINIMO


def test_autenticar(usuarios_repo, vecino):
    auth = Autenticar(usuarios_repo, FakeHasher())
    u = auth.ejecutar(email=vecino.email, password="secreta")
    assert u.id == vecino.id
    with pytest.raises(CredencialesInvalidas):
        auth.ejecutar(email=vecino.email, password="mala")
    with pytest.raises(CredencialesInvalidas):
        auth.ejecutar(email="noexiste@test.local", password="secreta")
