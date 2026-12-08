import os
import sqlite3
from datetime import datetime
from kivy.app import App


def _obtener_ruta_db():
    app = App.get_running_app()
    carpeta = app.user_data_dir if app else "."
    return os.path.join(carpeta, "historial.db")


def crear_tabla():
    with sqlite3.connect(_obtener_ruta_db()) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS historial (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                expresion TEXT NOT NULL,
                resultado TEXT NOT NULL,
                fecha TEXT NOT NULL
            )
        """)


def guardar_operacion(expresion, resultado):
    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")
    with sqlite3.connect(_obtener_ruta_db()) as conn:
        conn.execute(
            "INSERT INTO historial (expresion, resultado, fecha) VALUES (?, ?, ?)",
            (str(expresion), str(resultado), fecha),
        )


def obtener_historial():
    with sqlite3.connect(_obtener_ruta_db()) as conn:
        cursor = conn.execute(
            "SELECT id, expresion, resultado, fecha FROM historial ORDER BY id DESC"
        )
        return cursor.fetchall()


def borrar_historial():
    with sqlite3.connect(_obtener_ruta_db()) as conn:
        conn.execute("DELETE FROM historial")
