# Sistema de Incidencias — Jardín del Sol (v2)

## Arquitectura
Hexagonal estricta. `src/incidencias/domain/` y `application/` NUNCA importan de `infrastructure/`.
Casos de uso reciben puertos por constructor (wiring manual en `config/container.py`, sin framework de DI).
El router web solo traduce HTTP ↔ casos de uso; sin lógica de negocio ni de permisos.
Fuente de verdad funcional: `specs/` (00-glosario, 01-roles-y-permisos, 02-api-contract, 03-modelo-datos-v2, features/).

## Modelo v2 — invariantes
- 1 ADMIN en el sistema; 1 PRESIDENTE por comunidad; N vecinos. Garantizado por índices parciales únicos en BD ADEMÁS de validación en dominio.
- Comunidad: dirección embebida. Items revisables por comunidad con estados OK/VIGILAR/AVERIADO/EN_MANTENIMIENTO/FUERA_DE_SERVICIO.
- `revisiones_item` y `historial_estados` son append-only: la app nunca hace UPDATE/DELETE ahí. «Última revisión» siempre derivada (MAX timestamp), jamás campo editable.
- Reportes: `tipo` URGENTE|MANTENIMIENTO (ortogonal al estado) e `item_id` opcional.
- Contratos y facturas: muta solo ADMIN. Presupuestos: PRESIDENTE (su comunidad) y ADMIN.
- Paneles desde vistas SQL (v_panel_items, v_items_pendientes, v_estado_global), no agregación en Python.

## Reglas de negocio clave (reportes)
- Máquina de estados: NUEVA → VALIDADA → ESCALADA → EN_GESTION → RESUELTA → CERRADA
  (+ NUEVA→RECHAZADA, RESUELTA→REABIERTA→EN_GESTION). Fuente: `domain/value_objects.py::TRANSICIONES`.
- Visibilidad: VECINO lo suyo; PRESIDENTE su comunidad; ADMIN desde ESCALADA. Sin acceso ⇒ 404, nunca 403.
- Solo ADMIN adjunta FACTURAS a reportes. Fotos: creador o presidente de la comunidad.

## Seguridad — no negociable
- Enforcement de permisos en dominio/casos de uso, jamás solo en router o plantilla.
- Adjuntos: MIME por firma mágica (no extensión), máx 5MB, renombrado UUID, descarga solo autenticada con Content-Disposition: attachment.
- CSRF en todo POST autenticado (`deps.verificar_csrf`). Argon2id + tiempo ~constante + rate limit en login.
- CSP `default-src 'self'`: nada de CDNs; HTMX vendorizado en `static/`.
- Nunca loguear contraseñas, tokens ni contenido de adjuntos.

## Testing
- `pytest` desde raíz. Unit (fakes) → integración (SQLite :memory:) → e2e (TestClient).
- Feature nueva: primero tests unitarios desde los criterios Given/When/Then de su spec.
- Cobertura de domain/application ≥ 90%. Los invariantes de cardinalidad tienen test propio (BD e integración).

## Lo que NO debe hacer Claude Code aquí
- No añadir dependencias sin justificar (servidor muy limitado). No Django/Celery/Redis/SPA.
- No JS custom: lo que HTMX no cubra se resuelve server-side.
- No tocar `.env` ni `data/`. No hacer UPDATE/DELETE sobre tablas append-only.
