"""Configuración vía variables de entorno (12-factor). Nunca secretos en el repo."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="INC_", env_file=".env", extra="ignore")

    secret_key: str = "CHANGE-ME-IN-PRODUCTION"  # firmar cookies de sesión
    db_path: Path = Path("data/db/incidencias.sqlite3")
    db_url: str | None = None  # URL de conexión SQLAlchemy (ej: postgresql://user:pass@host/db)
    storage_path: Path = Path("data/storage")
    session_max_age_s: int = 8 * 3600  # 8h
    smtp_host: str = ""  # vacío => notificador a log (dev)
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "incidencias@jardindelsol.local"
    login_max_intentos: int = 5
    login_ventana_s: int = 300


settings = Settings()
