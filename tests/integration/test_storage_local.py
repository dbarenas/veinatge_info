import uuid

import pytest

from incidencias.domain.exceptions import AdjuntoInvalido, AdjuntoNoEncontrado
from incidencias.infrastructure.storage.local_storage import LocalFilesystemStorage


def test_roundtrip(tmp_path):
    st = LocalFilesystemStorage(tmp_path)
    key = str(uuid.uuid4())
    st.guardar(key, b"hola")
    assert st.leer(key) == b"hola"


def test_rechaza_path_traversal(tmp_path):
    st = LocalFilesystemStorage(tmp_path)
    with pytest.raises(AdjuntoInvalido):
        st.leer("../../etc/passwd")
    with pytest.raises(AdjuntoInvalido):
        st.guardar("../fuera.txt", b"x")


def test_no_encontrado(tmp_path):
    st = LocalFilesystemStorage(tmp_path)
    with pytest.raises(AdjuntoNoEncontrado):
        st.leer(str(uuid.uuid4()))
