# Incidencias · Jardín del Sol

Sistema web de gestión para comunidades de vecinos: reportes (urgente/mantenimiento) con máquina de estados, items revisables con paneles de estado y última revisión, contratos, presupuestos y facturas.

Este sistema implementa una **Arquitectura Hexagonal Estricta** (Puertos y Adaptadores) y está optimizado para desplegarse en servidores pequeños con bajos recursos, soportando tanto **SQLite** (con modo WAL) como **PostgreSQL**.

---

## 📋 Requerimientos del Sistema

- **Python 3.12** o superior
- **Base de datos:** SQLite3 (incluido por defecto) o PostgreSQL
- **Entorno de Contenedores:** Docker y Docker Compose (opcional, recomendado para producción)
- **Servidor Web / Proxy:** Caddy o Nginx (Caddyfile incluido con soporte TLS automático)

---

## 🚀 Arranque en Desarrollo

### 1. Clonar e Instalar dependencias
```bash
pip install -r requirements.txt
pip install -e .
```

### 2. Inicializar la Base de Datos con usuarios demo
```bash
python scripts/seed.py            # Genera usuarios demo (contraseña por defecto: cambiar-ya-123)
```

### 3. Ejecutar el servidor de desarrollo
```bash
uvicorn main:app --reload
```
Acceso en [http://localhost:8000](http://localhost:8000). Los usuarios demo creados son:
- **Administrador:** `admin@fincas.local`
- **Presidente:** `presidente@jardindelsol.local`
- **Vecino:** `vecina@jardindelsol.local`

---

## 🛠️ Guía de Despliegue en Producción (Servidor Pequeño)

El sistema está diseñado para ser extremadamente eficiente (consumiendo ~130 MB de RAM en producción).

### Opción A: Despliegue con SQLite (Recomendado para servidores de bajos recursos)
1. Copiar el archivo de variables de entorno:
   ```bash
   cp .env.example .env  # Genera o asigna una clave fuerte en INC_SECRET_KEY
   ```
2. Levantar los servicios con Docker Compose:
   ```bash
   docker compose up -d --build
   ```
3. Ejecutar el seed para crear usuarios iniciales seguros:
   ```bash
   docker compose exec web python scripts/seed.py 'tu-contrasena-segura'
   ```

### Opción B: Despliegue con PostgreSQL
1. En tu archivo `.env`, define la variable de conexión `INC_DB_URL`:
   ```env
   INC_DB_URL=postgresql://usuario:contraseña@host:puerto/nombre_bd
   ```
2. El sistema detectará automáticamente la URL y configurará el motor SQLAlchemy para PostgreSQL de forma automática, sin aplicar los pragmas exclusivos de SQLite.
3. Ejecuta `docker compose up -d --build` y el script de seed como se describe en la Opción A.

---

## 📂 Casos de Uso del Sistema (API & cURL)

La aplicación implementa los siguientes flujos funcionales descritos en `specs/`:

1. **Autenticación (Auth):** Inicio y cierre de sesión seguro mediante cookies firmadas, con protección contra fuerza bruta (Rate Limiting) y verificación CSRF en todo POST.
2. **Reportar Incidencia (Vecino/Presidente):** Creación de reportes urgentes o de mantenimiento asociados (o no) a items de la comunidad.
3. **Máquina de Estados:** Transiciones auditables:
   `NUEVA ➔ VALIDADA ➔ ESCALADA ➔ EN_GESTION ➔ RESUELTA ➔ CERRADA` (con historial append-only).
4. **Items y Paneles (Gestión de Mantenimiento):** Control del estado de items OK/VIGILAR/AVERIADO/EN_MANTENIMIENTO/FUERA_DE_SERVICIO con última revisión derivada y vistas de agregación SQL de alta eficiencia.
5. **Contratos, Presupuestos y Facturas:** Gestión y aprobación de presupuestos (por Presidentes/Admin), vinculación de contratos y registro de facturas por parte de la Administración.

### Probar los Casos de Uso con cURL
Hemos incluido un script de automatización y documentación en `scripts/curl_use_cases.sh` que demuestra cada caso de uso:
```bash
# Dar permisos de ejecución y correr el script
chmod +x scripts/curl_use_cases.sh
./scripts/curl_use_cases.sh
```

---

## 🧪 Pruebas Realizadas (Lista de Tests)

El proyecto cuenta con un robusto set de pruebas automatizadas con una cobertura del **93%** de todo el código de dominio y aplicación.

### 1. Pruebas Unitarias (`tests/unit/`)
- `test_maquina_estados.py`: Valida todo el ciclo de transiciones permitidas y prohibidas por rol, impidiendo que vecinos o presidentes ejecuten acciones sin visibilidad o permisos sobre la incidencia.
- `test_use_cases.py`: Verifica los casos de uso principales como reportar incidencia con validación de campos, comentarios que respetan la visibilidad, límite de tamaño de adjuntos (5MB), detección mágica de MIME por firma real (y no por extensión) para fotos y facturas.
- `test_visibilidad.py`: Comprueba que la visibilidad esté garantizada en dominio (los vecinos solo ven lo suyo, presidentes su comunidad y administración solo desde que está escalada).

### 2. Pruebas de Integración (`tests/integration/`)
- `test_repositorios_sql.py`: Verifica el correcto mapeo y persistencia de las entidades (Usuario, Incidencia, Historial, Adjuntos) en la base de datos SQL. Asegura que el historial sea estrictamente *append-only* y no se dupliquen registros en los guardados.
- `test_storage_local.py`: Valida el adaptador de almacenamiento físico en disco de los adjuntos, garantizando la inmunidad ante ataques de Path Traversal.

### 3. Pruebas E2E / de Extremo a Extremo (`tests/e2e/`)
- `test_web.py`: Ejecuta el flujo completo simulando peticiones HTTP reales de un Vecino, Presidente y Administrador. Comprueba la redirección al login, el rate limiter de login fallidos, el bloqueo ante peticiones POST sin token CSRF, cabeceras de seguridad web (X-Frame-Options: DENY, CSP estricto, etc.), y el flujo de descarga de adjuntos autenticado.

### Ejecución de Tests y Cobertura
```bash
# Ejecutar todas las pruebas de forma verbosa
pytest -v

# Obtener informe detallado de cobertura
pytest --cov=src/incidencias --cov-report=term-missing
```

---

## 🏗️ Estructura del Código (Arquitectura Hexagonal)
Ver `CLAUDE.md` para las reglas estrictas de desarrollo y seguridad, y las especificaciones completas bajo `specs/`.
