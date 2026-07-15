# Feature: Contratos y facturas (Administración)

## Criterios de aceptación
- Solo el admin crea/edita contratos (proveedor, concepto, importe anual, vigencia, PDF). Presidente consulta los de su comunidad.
- Solo el admin registra facturas con importe, proveedor, fecha y vínculos opcionales (reporte, contrato, presupuesto) y gestiona su estado (PENDIENTE/PAGADA/DISPUTADA).
- El presidente ve todas las facturas de su comunidad; el vecino solo las vinculadas a sus reportes.
- Intentos de mutación por no-admin ⇒ PermisoDenegado; sin visibilidad ⇒ 404.
