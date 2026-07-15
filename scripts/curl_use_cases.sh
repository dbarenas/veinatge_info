#!/bin/bash
# ==============================================================================
# Casos de uso con cURL — Sistema de Incidencias Jardín del Sol
# ==============================================================================
# Este script documenta y demuestra todos los casos de uso especificados
# para interactuar con la API mediante comandos cURL, simulando los flujos
# de Vecino, Presidente y Administrador.
#
# Requisitos:
#   1. Tener el servidor corriendo localmente (ej: uvicorn main:app --reload) en http://localhost:8000
#   2. Haber inicializado los usuarios de prueba (python scripts/seed.py)
# ==============================================================================

SERVER_URL="http://localhost:8000"
COOKIE_JAR="cookies.txt"

# Colores para salida informativa
GREEN='\033[0;32m'
NC='\033[0m' # No Color

echo -e "${GREEN}== 1. Verificación de salud (Healthcheck) ==${NC}"
curl -s "${SERVER_URL}/salud"
echo -e "\n"

# ------------------------------------------------------------------------------
# LOGIN
# ------------------------------------------------------------------------------
echo -e "${GREEN}== 2. Autenticación (Login como Vecina Carmen) ==${NC}"
# Realiza el POST de login y guarda las cookies de sesión en cookies.txt
curl -s -o /dev/null -D - \
  -X POST \
  -F "email=vecina@jardindelsol.local" \
  -F "password=cambiar-ya-123" \
  -c "${COOKIE_JAR}" \
  "${SERVER_URL}/login"

echo -e "\n${GREEN}== Cookies guardadas en ${COOKIE_JAR} ==${NC}"
cat "${COOKIE_JAR}"
echo -e "\n"

# ------------------------------------------------------------------------------
# LISTAR INCIDENCIAS
# ------------------------------------------------------------------------------
echo -e "${GREEN}== 3. Listar incidencias (como Vecino) ==${NC}"
curl -s -b "${COOKIE_JAR}" "${SERVER_URL}/incidencias" | grep -o "<title>.*</title>"
echo -e "\n"

# ------------------------------------------------------------------------------
# OBTENER CSRF Y REPORTAR NUEVA INCIDENCIA
# ------------------------------------------------------------------------------
echo -e "${GREEN}== 4. Obtener CSRF Token y Reportar Incidencia ==${NC}"
# Para reportar, primero visitamos la página de creación para extraer el CSRF Token generado
HTML_FORM=$(curl -s -b "${COOKIE_JAR}" -c "${COOKIE_JAR}" "${SERVER_URL}/incidencias/nueva")
CSRF_TOKEN=$(echo "$HTML_FORM" | grep -o 'name="csrf_token" value="[^"]*"' | cut -d'"' -f4)

if [ -z "$CSRF_TOKEN" ]; then
    echo "Error: No se pudo obtener el CSRF Token de /incidencias/nueva."
else
    echo "CSRF Token obtenido: ${CSRF_TOKEN}"

    # Reportamos la nueva incidencia enviando el CSRF Token en el formulario
    echo -e "${GREEN}Enviando reporte de incidencia...${NC}"
    curl -s -b "${COOKIE_JAR}" -c "${COOKIE_JAR}" -D - \
      -X POST \
      -F "titulo=Avería en ascensor principal" \
      -F "descripcion=El ascensor del bloque B se encuentra detenido en la planta 2." \
      -F "categoria=ASCENSORES" \
      -F "csrf_token=${CSRF_TOKEN}" \
      "${SERVER_URL}/incidencias" | grep -E "Location|HTTP/"
fi
echo -e "\n"

# NOTA: Para obtener el ID de la última incidencia y seguir interactuando con ella,
# se puede inspeccionar la cabecera 'Location' del redireccionamiento anterior, p.ej:
# Location: /incidencias/3f7b2c9e-4a6d-4e9f-8e1c-59e28f3a9b2c

echo -e "=============================================================================="
echo -e "Flujos de transiciones de estados especificados en specs/02-api-contract.md:"
echo -e "  - VECINO reporta incidencia (Estado: NUEVA)"
echo -e "  - PRESIDENTE valida (NUEVA -> VALIDADA) o rechaza (NUEVA -> RECHAZADA)"
echo -e "  - PRESIDENTE escala a administración (VALIDADA -> ESCALADA)"
echo -e "  - ADMIN inicia gestión (ESCALADA -> EN_GESTION)"
echo -e "  - ADMIN comenta, adjunta factura y marca resuelta (EN_GESTION -> RESUELTA)"
echo -e "  - VECINO / PRESIDENTE / ADMIN cierran definitivamente (RESUELTA -> CERRADA)"
echo -e "=============================================================================="

# Limpieza opcional del archivo temporal de cookies
# rm -f "${COOKIE_JAR}"
