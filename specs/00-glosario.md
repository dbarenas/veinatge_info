# Glosario (lenguaje ubicuo) — v2

- **Comunidad**: conjunto residencial con una dirección, un presidente y N vecinos.
- **Administración (ADMIN)**: la empresa administradora de fincas. **Única en el sistema.** Gestiona todo lo escalado, contratos y facturas; participa en presupuestos.
- **Presidente**: miembro de la Junta. **Uno por comunidad.** Valida/rechaza/escala reportes, gestiona items y presupuestos de su comunidad.
- **Vecino**: residente de una comunidad. Reporta y hace seguimiento de sus reportes; consulta los paneles de su comunidad.
- **Item**: elemento revisable de la comunidad (piscina, riego, ascensor, portón…). Tiene estado (OK / VIGILAR / AVERIADO / EN_MANTENIMIENTO / FUERA_DE_SERVICIO) y un historial de revisiones.
- **Revisión**: acto de comprobar un item (presidente o admin). Append-only; «última revisión» es la más reciente.
- **Reporte (incidencia)**: aviso de un problema. Se clasifica como **URGENTE** o **MANTENIMIENTO** y puede vincularse a un item. Sigue la máquina de estados.
- **Escalar**: pasar un reporte validado al ámbito de la administración.
- **Contrato**: acuerdo con un proveedor (concepto, importe anual, vigencia). Gestión exclusiva de administración.
- **Presupuesto**: oferta de un proveedor para una actuación. Flujo SOLICITADO → RECIBIDO → APROBADO/RECHAZADO. Gestionan administración y presidentes.
- **Factura**: documento de cobro con importe, proveedor y estado de pago. Gestión exclusiva de administración; puede vincularse a reporte, contrato o presupuesto.
- **Panel**: visualización agregada (items × estado × última revisión; pendientes con reportes; estado global).
- **Historial**: registro append-only de cambios (estados de reportes, revisiones de items).
