"""Punto de entrada: uvicorn main:app"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from incidencias.infrastructure.web.app import crear_app

app = crear_app()
