# Incidencias · Jardín del Sol

Sistema web de gestión para comunidades de vecinos: reportes (urgente/mantenimiento) con máquina de estados,
items revisables con paneles de estado y última revisión, contratos, presupuestos y facturas.
Tres roles (Vecino / Presidente único por comunidad / Administración única), arquitectura hexagonal, FastAPI + SQLite + HTMX.

## Arranque en desarrollo
```bash
pip install -r requirements.txt
python scripts/seed.py            # usuarios demo (contraseña: cambiar-ya-123)
uvicorn main:app --reload
# → http://localhost:8000  (admin@fincas.local / presidente@... / vecina@...)
```

## Tests
```bash
pip install pytest pytest-cov httpx
pytest -q --cov=src/incidencias
```

## Producción (servidor pequeño)
```bash
cp .env.example .env    # y genera INC_SECRET_KEY
docker compose up -d --build
docker compose exec web python scripts/seed.py 'contraseña-inicial-fuerte'
# backups: cron → scripts/backup_db.sh
```

## Estructura
Ver `CLAUDE.md` (reglas de arquitectura y seguridad) y `specs/` (fuente de verdad funcional).
