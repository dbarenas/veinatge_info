"""Crea usuarios de demostración. Uso: python scripts/seed.py"""
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from incidencias.config.container import construir_container
from incidencias.config.settings import settings
from incidencias.domain.entities import Usuario
from incidencias.domain.value_objects import Rol

DEMO = [
    ("admin@fincas.local", "Fincas Administración", Rol.ADMIN, "administracion"),
    ("presidente@jardindelsol.local", "Presidente Bloque 3", Rol.PRESIDENTE, "jardin-del-sol"),
    ("vecina@jardindelsol.local", "Carmen Vecina", Rol.VECINO, "jardin-del-sol"),
]

if __name__ == "__main__":
    c = construir_container(settings)
    password = sys.argv[1] if len(sys.argv) > 1 else "cambiar-ya-123"
    for email, nombre, rol, comunidad in DEMO:
        if c.usuarios.get_por_email(email):
            print(f"= ya existe {email}")
            continue
        c.usuarios.save(Usuario(
            id=str(uuid.uuid4()), email=email, nombre=nombre, rol=rol,
            comunidad_id=comunidad, password_hash=c.hasher.hash(password),
        ))
        print(f"+ creado {email} ({rol})")
    print(f"\nContraseña de todos: {password}\nCámbiala en producción.")
