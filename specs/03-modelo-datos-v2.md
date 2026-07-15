# Modelo de datos v2 — Comunidades, Items, Contratos, Facturas, Presupuestos

## Reglas de cardinalidad (invariantes)

- Existe **un único ADMIN** en todo el sistema (la administración de fincas).
- Cada comunidad tiene **exactamente un PRESIDENTE**.
- Cada comunidad tiene **N VECINOS**.
- Un vecino pertenece a una sola comunidad ⇒ tiene un único presidente y el único admin.
- Cada comunidad tiene **una dirección**.
- Cada comunidad tiene **una lista de items** revisables (piscina, riego, ascensores, portones…).

## Matriz de permisos

| Recurso | VECINO | PRESIDENTE | ADMIN |
|---|---|---|---|
| Items (crear/editar/revisar) | — | ✔ (su comunidad) | ✔ (todas) |
| Items (ver + reportar sobre ellos) | ✔ | ✔ | ✔ |
| Reportes (crear, seguir) | ✔ (los suyos) | ✔ | según escalado |
| Contratos | — | ver | ✔ gestión |
| Facturas | ver en su reporte | ver | ✔ gestión |
| Presupuestos | — | ✔ gestión | ✔ gestión |

## Diagrama ER

```
                    ┌─────────────┐
                    │ comunidades │ 1 ─── 1 dirección (embebida)
                    └──────┬──────┘
          1│               │1              │1
           │N              │N              │N
    ┌──────┴──────┐ ┌──────┴──────┐ ┌──────┴──────┐
    │  usuarios   │ │    items    │ │  contratos  │
    │ (1 PRES/com)│ └──────┬──────┘ └──────┬──────┘
    └──────┬──────┘   1│   │1              │
           │           │N  │N              │
           │N   ┌──────┴───┴───┐           │
    ┌──────┴────┤  incidencias │           │
    │           │ (tipo: URG/  │           │
    │           │  MANTENIM.)  │           │
    │           └──┬────────┬──┘           │
    │              │N       │N             │N
    │       ┌──────┴───┐ ┌──┴────────┐     │
    │       │ facturas ├─┤presupuestos│◄───┘
    │       └──────────┘ └───────────┘
    └── revisiones_item (append-only, N por item)
```

## DDL (SQLite / SQLAlchemy)

```sql
CREATE TABLE comunidades (
    id            TEXT PRIMARY KEY,           -- uuid
    nombre        TEXT NOT NULL,
    -- dirección embebida (1:1, sin tabla aparte)
    calle         TEXT NOT NULL,
    numero        TEXT NOT NULL DEFAULT '',
    codigo_postal TEXT NOT NULL,
    ciudad        TEXT NOT NULL,
    provincia     TEXT NOT NULL DEFAULT '',
    activa        INTEGER NOT NULL DEFAULT 1
);

-- usuarios: comunidad_id NULL solo para el ADMIN
CREATE TABLE usuarios (
    id            TEXT PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    nombre        TEXT NOT NULL,
    rol           TEXT NOT NULL CHECK (rol IN ('VECINO','PRESIDENTE','ADMIN')),
    comunidad_id  TEXT REFERENCES comunidades(id),
    password_hash TEXT NOT NULL,
    activo        INTEGER NOT NULL DEFAULT 1,
    CHECK ( (rol = 'ADMIN') = (comunidad_id IS NULL) )
);
-- exactamente 1 presidente por comunidad
CREATE UNIQUE INDEX ux_presidente_por_comunidad
    ON usuarios (comunidad_id) WHERE rol = 'PRESIDENTE' AND activo = 1;
-- un único admin en el sistema
CREATE UNIQUE INDEX ux_admin_unico
    ON usuarios (rol) WHERE rol = 'ADMIN' AND activo = 1;

-- items revisables de la comunidad
CREATE TABLE items (
    id            TEXT PRIMARY KEY,
    comunidad_id  TEXT NOT NULL REFERENCES comunidades(id),
    nombre        TEXT NOT NULL,              -- «Piscina», «Riego zona sur»…
    categoria     TEXT NOT NULL,              -- reutiliza Categoria del dominio
    estado        TEXT NOT NULL DEFAULT 'OK'
                  CHECK (estado IN ('OK','VIGILAR','AVERIADO','EN_MANTENIMIENTO','FUERA_DE_SERVICIO')),
    descripcion   TEXT NOT NULL DEFAULT '',
    activo        INTEGER NOT NULL DEFAULT 1,
    UNIQUE (comunidad_id, nombre)
);

-- historial de revisiones (append-only). «Última revisión» = MAX(timestamp)
CREATE TABLE revisiones_item (
    id                TEXT PRIMARY KEY,
    item_id           TEXT NOT NULL REFERENCES items(id),
    usuario_id        TEXT NOT NULL REFERENCES usuarios(id),  -- PRES o ADMIN
    estado_resultante TEXT NOT NULL,
    observaciones     TEXT NOT NULL DEFAULT '',
    timestamp         TEXT NOT NULL
);
CREATE INDEX ix_revisiones_item ON revisiones_item (item_id, timestamp DESC);

-- incidencias (reportes): se amplía la tabla existente
ALTER TABLE incidencias ADD COLUMN item_id TEXT REFERENCES items(id); -- opcional
ALTER TABLE incidencias ADD COLUMN tipo TEXT NOT NULL DEFAULT 'MANTENIMIENTO'
    CHECK (tipo IN ('URGENTE','MANTENIMIENTO'));

-- contratos: gestión exclusiva ADMIN
CREATE TABLE contratos (
    id            TEXT PRIMARY KEY,
    comunidad_id  TEXT NOT NULL REFERENCES comunidades(id),
    proveedor     TEXT NOT NULL,
    concepto      TEXT NOT NULL,              -- «Mantenimiento piscina 2026»
    importe_anual REAL NOT NULL CHECK (importe_anual >= 0),
    fecha_inicio  TEXT NOT NULL,
    fecha_fin     TEXT,
    estado        TEXT NOT NULL DEFAULT 'VIGENTE'
                  CHECK (estado IN ('BORRADOR','VIGENTE','VENCIDO','RESCINDIDO')),
    adjunto_id    TEXT REFERENCES adjuntos(id)  -- PDF del contrato
);

-- facturas: se eleva de «adjunto tipo FACTURA» a entidad propia
CREATE TABLE facturas (
    id             TEXT PRIMARY KEY,
    comunidad_id   TEXT NOT NULL REFERENCES comunidades(id),
    incidencia_id  TEXT REFERENCES incidencias(id),   -- opcional
    contrato_id    TEXT REFERENCES contratos(id),     -- opcional
    presupuesto_id TEXT REFERENCES presupuestos(id),  -- opcional
    proveedor      TEXT NOT NULL,
    concepto       TEXT NOT NULL,
    importe        REAL NOT NULL CHECK (importe >= 0),
    fecha_emision  TEXT NOT NULL,
    estado         TEXT NOT NULL DEFAULT 'PENDIENTE'
                   CHECK (estado IN ('PENDIENTE','PAGADA','DISPUTADA')),
    adjunto_id     TEXT REFERENCES adjuntos(id)
);

-- presupuestos: gestión ADMIN + PRESIDENTE (aprobación)
CREATE TABLE presupuestos (
    id             TEXT PRIMARY KEY,
    comunidad_id   TEXT NOT NULL REFERENCES comunidades(id),
    incidencia_id  TEXT REFERENCES incidencias(id),
    item_id        TEXT REFERENCES items(id),
    proveedor      TEXT NOT NULL,
    concepto       TEXT NOT NULL,
    importe        REAL NOT NULL CHECK (importe >= 0),
    estado         TEXT NOT NULL DEFAULT 'SOLICITADO'
                   CHECK (estado IN ('SOLICITADO','RECIBIDO','APROBADO','RECHAZADO')),
    solicitado_por TEXT NOT NULL REFERENCES usuarios(id),
    resuelto_por   TEXT REFERENCES usuarios(id),      -- quien aprueba/rechaza
    fecha          TEXT NOT NULL,
    adjunto_id     TEXT REFERENCES adjuntos(id)
);
```

## Vistas SQL para los paneles

```sql
-- Panel 1: items vs estado vs última revisión
CREATE VIEW v_panel_items AS
SELECT i.id, i.comunidad_id, c.nombre AS comunidad, i.nombre, i.categoria, i.estado,
       (SELECT MAX(r.timestamp) FROM revisiones_item r WHERE r.item_id = i.id)   AS ultima_revision,
       (SELECT u.nombre FROM revisiones_item r JOIN usuarios u ON u.id = r.usuario_id
         WHERE r.item_id = i.id ORDER BY r.timestamp DESC LIMIT 1)               AS revisado_por,
       (SELECT COUNT(*) FROM incidencias inc
         WHERE inc.item_id = i.id
           AND inc.estado NOT IN ('CERRADA','RECHAZADA'))                        AS reportes_abiertos,
       (SELECT COUNT(*) FROM incidencias inc
         WHERE inc.item_id = i.id AND inc.tipo = 'URGENTE'
           AND inc.estado NOT IN ('CERRADA','RECHAZADA'))                        AS urgentes_abiertos
FROM items i JOIN comunidades c ON c.id = i.comunidad_id
WHERE i.activo = 1;

-- Panel 2: items pendientes (con reportes abiertos o estado degradado)
CREATE VIEW v_items_pendientes AS
SELECT * FROM v_panel_items
WHERE reportes_abiertos > 0 OR estado IN ('VIGILAR','AVERIADO','EN_MANTENIMIENTO','FUERA_DE_SERVICIO')
ORDER BY urgentes_abiertos DESC, reportes_abiertos DESC;

-- Panel 3: estado global (para ADMIN, todas las comunidades)
CREATE VIEW v_estado_global AS
SELECT comunidad_id, comunidad,
       COUNT(*)                                            AS total_items,
       SUM(estado = 'OK')                                  AS ok,
       SUM(estado IN ('VIGILAR'))                          AS vigilar,
       SUM(estado IN ('AVERIADO','FUERA_DE_SERVICIO'))     AS averiados,
       SUM(estado = 'EN_MANTENIMIENTO')                    AS en_mantenimiento,
       SUM(reportes_abiertos)                              AS reportes_abiertos,
       SUM(urgentes_abiertos)                              AS urgentes,
       MIN(ultima_revision)                                AS revision_mas_antigua
FROM v_panel_items GROUP BY comunidad_id, comunidad;
```

## Decisiones de diseño

1. **Dirección embebida en `comunidades`**: relación 1:1 estricta ⇒ sin tabla aparte (menos JOINs en servidor pequeño).
2. **Invariantes como índices parciales**, no solo validación en app: `ux_presidente_por_comunidad` y `ux_admin_unico` hacen imposible violar la cardinalidad aunque haya un bug. El dominio valida primero para dar error legible.
3. **`revisiones_item` append-only** (mismo patrón que `historial_estados`): "última revisión" es un dato derivado, nunca un campo editable ⇒ auditable ante la Junta.
4. **Factura como entidad**, ya no solo adjunto: necesita importe, proveedor, estado de pago y vínculos opcionales a incidencia / contrato / presupuesto para la trazabilidad gasto ↔ origen.
5. **Presupuesto con doble firma implícita**: `solicitado_por` (pres o admin) y `resuelto_por` (quien aprueba/rechaza). Un presupuesto APROBADO puede generar factura (FK `presupuesto_id`).
6. **`tipo` en incidencias (URGENTE/MANTENIMIENTO)** es ortogonal al estado: urgente afecta a ordenación y notificación, no a la máquina de estados.
7. **`item_id` opcional en incidencias**: un reporte puede referirse a un item del checklist o ser libre ("ruido en el garaje").
