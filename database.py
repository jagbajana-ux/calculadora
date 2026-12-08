"""Historial de la calculadora con SQLite."""
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calculadora.db")


def _conectar():
    return sqlite3.connect(DB_PATH)


def crear_tabla():
    with _conectar() as con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS historial ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "expresion TEXT NOT NULL, "
            "resultado TEXT NOT NULL)"
        )


def guardar_operacion(expresion, resultado):
    with _conectar() as con:
        con.execute(
            "INSERT INTO historial (expresion, resultado) VALUES (?, ?)",
            (expresion, str(resultado)),
        )


def obtener_historial(limite=50):
    """Devuelve las últimas operaciones: lista de (id, expresion, resultado)."""
    with _conectar() as con:
        return con.execute(
            "SELECT id, expresion, resultado FROM historial ORDER BY id DESC LIMIT ?",
            (limite,),
        ).fetchall()


def borrar_historial():
    with _conectar() as con:
        con.execute("DELETE FROM historial")
