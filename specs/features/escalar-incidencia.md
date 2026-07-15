# Feature: Validar y escalar (Presidente)

## Criterios de aceptación
- DADO una incidencia NUEVA de su comunidad, el PRESIDENTE puede VALIDARLA o RECHAZARLA con comentario.
- DADO una VALIDADA, puede ESCALARLA; desde entonces es visible para ADMIN.
- Un presidente de otra comunidad no puede actuar (PermisoDenegado) ni verla.
- Cada transición notifica por email al creador si no es él quien la ejecuta.
