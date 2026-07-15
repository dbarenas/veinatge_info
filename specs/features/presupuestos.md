# Feature: Presupuestos

## Criterios de aceptación
- Presidente o admin registran un presupuesto (proveedor, concepto, importe) opcionalmente vinculado a reporte o item, en estado SOLICITADO.
- Al adjuntar el documento del proveedor pasa a RECIBIDO.
- Presidente (su comunidad) o admin lo APRUEBAN o RECHAZAN; queda registrado resuelto_por.
- Un vecino no ve /presupuestos (404/redirect).
- Un presupuesto APROBADO puede referenciarse desde una factura.
