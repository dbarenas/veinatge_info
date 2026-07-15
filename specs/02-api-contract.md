# Contrato de endpoints (fuente de verdad) — v2

Todos los POST autenticados exigen `csrf_token`. Peticiones HTMX (`HX-Request`) reciben fragmento; el resto, 303.
Sin visibilidad ⇒ 404.

## Auth
| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| GET | /login | — | Formulario |
| POST | /login | rate-limited | Cookie de sesión firmada |
| POST | /logout | sesión | Cierra sesión |
| GET | /salud | — | Healthcheck |

## Reportes (incidencias)
| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| GET | /incidencias | sesión | Listado por rol; filtros `?tipo=URGENTE&item={id}` |
| GET | /incidencias/nueva | sesión | Formulario (incluye `tipo` y `item_id` opcional) |
| POST | /incidencias | sesión+CSRF | Crear (VECINO/PRESIDENTE) |
| GET | /incidencias/{id} | sesión | Detalle |
| POST | /incidencias/{id}/transicion | sesión+CSRF | `nuevo_estado`, `comentario` |
| POST | /incidencias/{id}/comentarios | sesión+CSRF | Feedback |
| POST | /incidencias/{id}/adjuntos | sesión+CSRF | `tipo`, `archivo` |
| GET | /incidencias/{id}/adjuntos/{aid} | sesión | Descarga attachment |

## Items y paneles
| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| GET | /items | sesión | Panel items × estado × última revisión (comunidad; admin: `?comunidad=`) |
| GET | /items/pendientes | sesión | Items con reportes abiertos o estado degradado |
| GET | /items/global | ADMIN | Estado global agregado por comunidad |
| POST | /items | PRES/ADMIN+CSRF | Crear item |
| GET | /items/{id} | sesión | Detalle: estado, revisiones, reportes vinculados |
| POST | /items/{id} | PRES/ADMIN+CSRF | Editar nombre/categoría/activo |
| POST | /items/{id}/revisiones | PRES/ADMIN+CSRF | Registrar revisión: `estado_resultante`, `observaciones` |

## Contratos (gestión ADMIN)
| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| GET | /contratos | PRES/ADMIN | Lista (presidente: solo su comunidad) |
| POST | /contratos | ADMIN+CSRF | Crear |
| GET | /contratos/{id} | PRES/ADMIN | Detalle + PDF |
| POST | /contratos/{id} | ADMIN+CSRF | Editar / cambiar estado |

## Presupuestos (gestión PRES + ADMIN)
| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| GET | /presupuestos | PRES/ADMIN | Lista con filtro `?estado=` |
| POST | /presupuestos | PRES/ADMIN+CSRF | Solicitar/registrar |
| GET | /presupuestos/{id} | PRES/ADMIN | Detalle + documento |
| POST | /presupuestos/{id}/resolver | PRES/ADMIN+CSRF | `estado`: APROBADO/RECHAZADO |

## Facturas (gestión ADMIN)
| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| GET | /facturas | sesión | ADMIN todas; PRES su comunidad; VECINO las de sus reportes |
| POST | /facturas | ADMIN+CSRF | Registrar (vínculos opcionales: reporte/contrato/presupuesto) |
| GET | /facturas/{id} | sesión | Detalle + PDF (misma visibilidad) |
| POST | /facturas/{id} | ADMIN+CSRF | Cambiar estado de pago |
