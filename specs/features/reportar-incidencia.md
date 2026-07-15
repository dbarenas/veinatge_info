# Feature: Reportar incidencia

## Contexto
Un vecino detecta un problema en zonas comunes y lo comunica formalmente.

## Criterios de aceptación
- DADO un vecino autenticado, CUANDO envía título, categoría y descripción válidos,
  ENTONCES se crea la incidencia en estado NUEVA, asociada a su comunidad, con entrada en el historial.
- DADO un usuario ADMIN, CUANDO intenta reportar, ENTONCES recibe PermisoDenegado.
- DADO título vacío o >200 chars, o descripción >5000, ENTONCES error de validación.
- El creador puede adjuntar fotos (jpeg/png/webp, ≤5MB) tras crearla.
