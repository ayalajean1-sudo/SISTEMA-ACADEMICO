# Sistema Académico ESPOCH (Flask + Turso)

## Archivos
- `app.py`: aplicación Flask y conexión con Turso/libSQL.
- `templates/index.html`: formulario, tabla y resumen.
- `requirements.txt`: dependencias.

## Ejecutar localmente
1. Instalar dependencias: `pip install -r requirements.txt`
2. Configurar las variables de entorno:
   - `TURSO_DATABASE_URL`: URL de la base de datos.
   - `TURSO_AUTH_TOKEN`: token de autenticación real de Turso.
   - `FLASK_SECRET_KEY`: clave aleatoria para sesiones/flash.
3. Iniciar: `python app.py` o `gunicorn app:app`

## Publicar en Render
- Subir esta carpeta a un repositorio GitHub.
- Crear un Web Service conectado al repositorio.
- Build Command: `pip install -r requirements.txt`
- Start Command: `gunicorn app:app`
- Añadir las variables `TURSO_DATABASE_URL`, `TURSO_AUTH_TOKEN` y `FLASK_SECRET_KEY` en Environment.
- Render define `PORT`; la aplicación también lo usa cuando se ejecuta directamente con Python.

La tabla `estudiantes` se crea automáticamente. No subas el token al repositorio ni lo escribas dentro del código.
