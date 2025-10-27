import sqlite3
from datetime import date

def init_db():
    conn = sqlite3.connect('usuarios.db')
    cursor = conn.cursor()

    # Tabla de usuarios
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            nombre TEXT NOT NULL,
            apellido TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')

    # Tabla de libros
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS libros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            autor TEXT NOT NULL,
            anio INTEGER,
            genero TEXT,
            disponibilidad TEXT DEFAULT 'Sí'
        )
    ''')

    # Tabla de préstamos
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS prestamos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_libro INTEGER NOT NULL,
            id_usuario INTEGER NOT NULL,
            fecha_prestamo TEXT NOT NULL,
            fecha_devolucion TEXT,
            FOREIGN KEY (id_libro) REFERENCES libros(id),
            FOREIGN KEY (id_usuario) REFERENCES usuarios(id)
        )
    ''')

    # Guardar cambios y cerrar conexión
    conn.commit()
    conn.close()

    print("✅ Tablas creadas correctamente: usuarios, libros (con fecha_agregado)")

# Ejecutar la función
if __name__ == "__main__":
    init_db()
