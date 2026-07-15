# Roles, visibilidad y permisos — v2

## Cardinalidades (invariantes de sistema)
- 1 ADMIN en todo el sistema (índice parcial único en BD).
- 1 PRESIDENTE por comunidad (índice parcial único en BD).
- N VECINOS por comunidad; cada vecino pertenece a una sola comunidad.
- El ADMIN no pertenece a ninguna comunidad (`comunidad_id IS NULL`).

## Matriz de permisos por recurso

| Recurso | VECINO | PRESIDENTE | ADMIN |
|---|---|---|---|
| Reportes: crear | ✔ | ✔ | — |
| Reportes: ver | los suyos | su comunidad | desde ESCALADA |
| Reportes: validar/rechazar/escalar | — | ✔ su comunidad | — |
| Reportes: gestionar/resolver/cerrar | — | — | ✔ |
| Reportes: reabrir | ✔ solo los suyos | ✔ | — |
| Items: ver + panel | ✔ su comunidad | ✔ su comunidad | ✔ todas |
| Items: crear/editar/revisar/cambiar estado | — | ✔ su comunidad | ✔ todas |
| Contratos: gestionar (CRUD) | — | — | ✔ |
| Contratos: ver | — | ✔ su comunidad | ✔ |
| Facturas: gestionar (CRUD, estado pago) | — | — | ✔ |
| Facturas: ver | en sus reportes | ✔ su comunidad | ✔ |
| Presupuestos: solicitar/registrar | — | ✔ su comunidad | ✔ |
| Presupuestos: aprobar/rechazar | — | ✔ su comunidad | ✔ |
| Adjuntos FOTO | creador | ✔ su comunidad | ✔ |
| Adjuntos FACTURA (sobre reporte) | — | — | ✔ |

Sin visibilidad ⇒ 404 (no filtrar existencia). Enforcement en dominio/casos de uso, nunca solo en router.

## Máquina de estados de reportes (sin cambios)
| De | A | Quién |
|---|---|---|
| NUEVA | VALIDADA | PRESIDENTE |
| NUEVA | RECHAZADA | PRESIDENTE |
| VALIDADA | ESCALADA | PRESIDENTE |
| ESCALADA | EN_GESTION | ADMIN |
| EN_GESTION | RESUELTA | ADMIN |
| RESUELTA | CERRADA | ADMIN |
| RESUELTA | REABIERTA | VECINO (solo creador) o PRESIDENTE |
| REABIERTA | EN_GESTION | ADMIN |

## Clasificación de reportes
- `tipo`: **URGENTE** | **MANTENIMIENTO**. Ortogonal al estado.
- URGENTE ⇒ primero en listados/paneles y notificación inmediata a presidente (y a admin si ya está escalado).

## Estados de item
OK · VIGILAR · AVERIADO · EN_MANTENIMIENTO · FUERA_DE_SERVICIO.
El estado lo fijan presidente/admin al revisar; los reportes abiertos vinculados se muestran junto al item.

## Presupuestos
SOLICITADO → RECIBIDO → APROBADO | RECHAZADO.
`solicitado_por` y `resuelto_por` quedan registrados (presidente o admin). Un APROBADO puede vincularse a factura.

## Contratos
BORRADOR → VIGENTE → VENCIDO | RESCINDIDO. Solo admin muta; presidente consulta los de su comunidad.

## Facturas
PENDIENTE → PAGADA | DISPUTADA. Solo admin muta. Visibles para presidente (comunidad) y vecino (si cuelgan de su reporte).
