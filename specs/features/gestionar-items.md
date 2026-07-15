# Feature: Items revisables y revisiones

## Criterios de aceptación
- DADO un presidente, CUANDO crea un item en su comunidad con nombre único, ENTONCES aparece en el panel con estado OK y sin revisiones.
- DADO presidente o admin, CUANDO registran una revisión con estado_resultante y observaciones, ENTONCES el estado del item se actualiza y la revisión queda en historial append-only.
- Un presidente NO puede crear/revisar items de otra comunidad (PermisoDenegado).
- Un vecino NO puede crear ni revisar items, pero SÍ verlos y vincular sus reportes a ellos.
- El panel muestra por item: estado, última revisión (fecha y quién), nº reportes abiertos y nº urgentes.
