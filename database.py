import sqlite3
import os

DB_FILE = "sentencias.db"

def connect_db():
    """Crea la conexión a la base de datos y las tablas si no existen."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Crear tabla de sentencias si no existe
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sentencias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_archivo TEXT NOT NULL,
            ruta_archivo TEXT NOT NULL UNIQUE,
            contenido_texto TEXT,
            fecha_carga TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    return conn

def add_sentence(nombre_archivo, ruta_archivo, contenido_texto):
    """Añade una nueva sentencia a la base de datos."""
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO sentencias (nombre_archivo, ruta_archivo, contenido_texto) VALUES (?, ?, ?)", (nombre_archivo, ruta_archivo, contenido_texto))
        conn.commit()
    except sqlite3.IntegrityError:
        print(f"Error: La sentencia en la ruta {ruta_archivo} ya existe en la base de datos.")
        return None
    finally:
        conn.close()
    return cursor.lastrowid

def get_all_sentences():
    """Obtiene todas las sentencias de la base de datos."""
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nombre_archivo, fecha_carga FROM sentencias ORDER BY fecha_carga DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_all_sentences_with_content():
    """Obtiene todas las sentencias con su contenido de texto para la IA."""
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nombre_archivo, contenido_texto FROM sentencias")
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_sentence_path_by_id(sentence_id):
    """Obtiene la ruta de archivo de una sentencia específica por su ID."""
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT ruta_archivo FROM sentencias WHERE id = ?", (sentence_id,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None
