import os
from flask import Flask, render_template, request, redirect, url_for, flash
import libsql

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "cambia-esta-clave-en-render")

DATABASE_URL = os.environ.get("TURSO_DATABASE_URL", "").strip()
AUTH_TOKEN = os.environ.get("TURSO_AUTH_TOKEN", "").strip()


def get_connection():
    """Abre una conexión a Turso usando las variables de entorno."""
    if not DATABASE_URL or not AUTH_TOKEN:
        raise RuntimeError(
            "Faltan TURSO_DATABASE_URL o TURSO_AUTH_TOKEN en las variables de entorno."
        )
    return libsql.connect(
        "file:academico.db",
        sync_url=DATABASE_URL,
        auth_token=AUTH_TOKEN
    )


def init_db():
    conn = get_connection()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS estudiantes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                nota_medio REAL NOT NULL,
                nota_fin REAL NOT NULL,
                asistencia REAL NOT NULL,
                promedio REAL,
                nota_recuperacion REAL,
                promedio_recuperacion REAL,
                resultado TEXT NOT NULL,
                fecha_registro TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
    finally:
        conn.close()


def evaluar_estudiante(nombre, nota_medio, nota_fin, asistencia, nota_recuperacion):
    """Aplica las reglas del algoritmo académico proporcionado."""
    promedio = (nota_medio + nota_fin) / 2
    promedio_recuperacion = None

    if asistencia < 75:
        resultado = "Reprobado por falta"
    elif promedio >= 7:
        resultado = "Aprobado"
    elif promedio < 4:
        resultado = "Reprobado por notas"
    else:
        if nota_recuperacion is None:
            raise ValueError("Debe ingresar la nota de recuperación para este promedio.")
        promedio_recuperacion = (promedio + nota_recuperacion) / 2
        if promedio_recuperacion >= 7:
            resultado = "Aprobado con recuperación"
        else:
            resultado = "Reprobado por notas"

    return promedio, promedio_recuperacion, resultado


@app.route("/", methods=["GET"])
def index():
    try:
        init_db()
        conn = get_connection()
        try:
            rows = conn.execute("""
                SELECT id, nombre, nota_medio, nota_fin, asistencia, promedio,
                       nota_recuperacion, promedio_recuperacion, resultado,
                       fecha_registro
                FROM estudiantes
                ORDER BY id DESC
            """).fetchall()
        finally:
            conn.close()
    except Exception as exc:
        rows = []
        flash(f"No se pudo conectar con Turso: {exc}", "error")

    total = len(rows)
    aprobados = sum(1 for row in rows if "Aprobado" in row[8])
    reprobados = total - aprobados

    return render_template(
        "index.html",
        estudiantes=rows,
        total=total,
        aprobados=aprobados,
        reprobados=reprobados
    )


@app.route("/guardar", methods=["POST"])
def guardar():
    try:
        nombre = request.form.get("nombre", "").strip()
        if not nombre:
            raise ValueError("Ingrese el nombre y apellido del estudiante.")

        nota_medio = float(request.form.get("nota_medio", ""))
        nota_fin = float(request.form.get("nota_fin", ""))
        asistencia = float(request.form.get("asistencia", ""))

        for etiqueta, valor, maximo in [
            ("Nota de medio ciclo", nota_medio, 10),
            ("Nota de fin de ciclo", nota_fin, 10),
            ("Asistencia", asistencia, 100),
        ]:
            if not 0 <= valor <= maximo:
                raise ValueError(f"{etiqueta}: ingrese un valor entre 0 y {maximo}.")

        promedio = (nota_medio + nota_fin) / 2
        nota_recuperacion = None

        # La recuperación solo corresponde cuando la asistencia es suficiente
        # y el promedio está entre 4 (incluido) y 7 (excluido).
        if asistencia >= 75 and 4 <= promedio < 7:
            raw_recuperacion = request.form.get("nota_recuperacion", "").strip()
            if raw_recuperacion == "":
                raise ValueError("Este estudiante debe rendir recuperación. Ingrese la nota.")
            nota_recuperacion = float(raw_recuperacion)
            if not 0 <= nota_recuperacion <= 10:
                raise ValueError("La nota de recuperación debe estar entre 0 y 10.")

        promedio, promedio_recuperacion, resultado = evaluar_estudiante(
            nombre, nota_medio, nota_fin, asistencia, nota_recuperacion
        )

        init_db()
        conn = get_connection()
        try:
            conn.execute("""
                INSERT INTO estudiantes (
                    nombre, nota_medio, nota_fin, asistencia, promedio,
                    nota_recuperacion, promedio_recuperacion, resultado
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                nombre, nota_medio, nota_fin, asistencia, promedio,
                nota_recuperacion, promedio_recuperacion, resultado
            ))
            conn.commit()
        finally:
            conn.close()

        flash(f"Registro guardado correctamente: {resultado}.", "success")

    except ValueError as exc:
        flash(str(exc), "error")
    except Exception as exc:
        flash(f"No se pudo guardar el registro: {exc}", "error")

    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
