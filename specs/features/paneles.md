# Feature: Paneles de visualización

## Criterios de aceptación
- Panel items (/items): tabla item × estado × última revisión × reportes abiertos. Vecino/presidente ven su comunidad; admin elige comunidad.
- Panel pendientes (/items/pendientes): solo items con reportes abiertos o estado ≠ OK, ordenados por urgentes desc, luego reportes desc.
- Panel global (/items/global, solo ADMIN): por comunidad, conteo de items por estado, reportes abiertos, urgentes y revisión más antigua.
- Los reportes URGENTES se destacan visualmente en todos los listados.
- Fuente de datos: vistas SQL v_panel_items, v_items_pendientes, v_estado_global (spec 03).
