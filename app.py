from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3, bcrypt, os
from datetime import datetime, date

app = Flask(__name__)
app.secret_key = "clave_secreta"

# Ruta de la base de datos
DB_PATH = os.path.join(os.path.dirname(__file__), "usuarios.db")

# ------------------ BASE DE DATOS ------------------

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Tabla de usuarios (con nombre, apellido y email)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            nombre TEXT NOT NULL,
            apellido TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL
        )
    ''')

    # Tabla de libros (extendida)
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
        CREATE TABLE IF NOT EXISTS prestamo (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_libro INTEGER NOT NULL,
            id_usuario INTEGER NOT NULL,
            fecha_prestamo TEXT NOT NULL,
            fecha_devolucion TEXT,
            FOREIGN KEY (id_libro) REFERENCES libros(id),
            FOREIGN KEY (id_usuario) REFERENCES usuarios(id)
        )
    ''')

    conn.commit()
    conn.close()

init_db()

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ------------------ USUARIOS ------------------

@app.route("/")
def home():
    if "username" in session:
        return redirect(url_for("biblioteca"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password_input = request.form["password"].encode("utf-8")

        conn = get_db_connection()
        user = conn.execute("SELECT * FROM usuarios WHERE username=?", (username,)).fetchone()
        conn.close()

        if user:
            hashed_password = user["password"].encode("utf-8")
            if bcrypt.checkpw(password_input, hashed_password):
                session["username"] = username
                flash("Inicio de sesión exitoso", "success")
                return redirect(url_for("biblioteca"))

        flash("Usuario o contraseña incorrectos", "danger")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        nombre = request.form["nombre"]
        apellido = request.form["apellido"]
        email = request.form["email"]
        username = request.form["username"]
        password = request.form["password"].encode("utf-8")
        hashed = bcrypt.hashpw(password, bcrypt.gensalt()).decode("utf-8")

        try:
            conn = get_db_connection()
            conn.execute('''
                INSERT INTO usuarios (username, password, nombre, apellido, email)
                VALUES (?, ?, ?, ?, ?)
            ''', (username, hashed, nombre, apellido, email))
            conn.commit()
            conn.close()
            flash("Usuario registrado con éxito", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("El usuario o email ya existen", "danger")

    return render_template("register.html")

@app.route("/logout")
def logout():
    session.pop("username", None)
    flash("Sesión cerrada", "info")
    return redirect(url_for("login"))

# ------------------ BIBLIOTECA ------------------

@app.route("/biblioteca")
def biblioteca():
    if "username" not in session:
        flash("Debes iniciar sesión para acceder a la biblioteca", "danger")
        return redirect(url_for("login"))

    conn = get_db_connection()
    libros = conn.execute("SELECT * FROM libros").fetchall()
    conn.close()
    return render_template("biblioteca.html", libros=libros)

@app.route("/agr_libro", methods=["POST"])
def agregar_libro():
    if "username" not in session:
        flash("Debes iniciar sesión para agregar libros", "danger")
        return redirect(url_for("login"))

    titulo = request.form["titulo"]
    autor = request.form["autor"]
    anio = request.form.get("anio")
    genero = request.form.get("genero")
    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")

    conn = get_db_connection()
    conn.execute(
        "INSERT INTO libros (titulo, autor, anio, genero, disponibilidad) VALUES (?, ?, ?, ?, ?)",
        (titulo, autor, anio, genero, "Sí")
    )
    conn.commit()
    conn.close()

    flash("Libro agregado con éxito", "success")
    return redirect(url_for("biblioteca"))

@app.route("/eliminar_libro/<int:id>")
def eliminar_libro(id):
    if "username" not in session:
        flash("Debes iniciar sesión para eliminar libros", "danger")
        return redirect(url_for("login"))

    conn = get_db_connection()
    conn.execute("DELETE FROM libros WHERE id=?", (id,))
    conn.commit()
    conn.close()

    flash("Libro eliminado correctamente", "info")
    return redirect(url_for("biblioteca"))

@app.route("/editar_libro/<int:id>", methods=["GET", "POST"])
def editar_libro(id):
    if "username" not in session:
        flash("Debes iniciar sesión para modificar libros", "danger")
        return redirect(url_for("login"))

    conn = get_db_connection()
    libro = conn.execute("SELECT * FROM libros WHERE id=?", (id,)).fetchone()

    if request.method == "POST":
        nuevo_titulo = request.form["titulo"]
        nuevo_autor = request.form["autor"]
        nuevo_anio = request.form["anio"]
        nuevo_genero = request.form["genero"]
        conn.execute(
            "UPDATE libros SET titulo=?, autor=?, anio=?, genero=? WHERE id=?",
            (nuevo_titulo, nuevo_autor, nuevo_anio, nuevo_genero, id)
        )
        conn.commit()
        conn.close()
        flash("Libro modificado con éxito", "success")
        return redirect(url_for("biblioteca"))

    conn.close()
    return render_template("editar_libro.html", libro=libro)

@app.route("/buscar_libro", methods=["POST"])
def buscar_libro():
    if "username" not in session:
        flash("Debes iniciar sesión para buscar libros", "danger")
        return redirect(url_for("login"))

    termino = request.form["termino"]

    conn = get_db_connection()
    libros = conn.execute(
        "SELECT * FROM libros WHERE titulo LIKE ? OR autor LIKE ?",
        ('%' + termino + '%', '%' + termino + '%')
    ).fetchall()
    conn.close()

    return render_template("biblioteca.html", libros=libros, busqueda=termino)

# ------------------ PRÉSTAMOS ------------------

from datetime import datetime

@app.route("/prestamo")
def prestamo():
    if "username" not in session:
        flash("Debes iniciar sesión para acceder a los préstamos", "danger")
        return redirect(url_for("login"))

    conn = get_db_connection()
    prestamo = conn.execute("""
        SELECT p.id, l.titulo AS libro_titulo, p.usuario, p.fecha_prestamo, p.fecha_devolucion
        FROM prestamo p
        JOIN libros l ON p.id_libro = l.id
        ORDER BY p.id DESC
    """).fetchall()
    conn.close()

    return render_template("prestamo.html", prestamo=prestamo)


@app.route("/nuevo_prestamo", methods=["GET", "POST"])
def nuevo_prestamo():
    if "username" not in session:
        flash("Debes iniciar sesión para registrar un préstamo", "danger")
        return redirect(url_for("login"))

    conn = get_db_connection()

    if request.method == "POST":
        libro_id = request.form["libro_id"]
        usuario = request.form["usuario"]
        fecha_prestamo = request.form["fecha_prestamo"]

        conn.execute("""
            INSERT INTO prestamo (id_libro, usuario, fecha_prestamo)
            VALUES (?, ?, ?)
        """, (libro_id, usuario, fecha_prestamo))

        # Cambiamos la disponibilidad del libro a "No"
        conn.execute("UPDATE libros SET disponibilidad = 'No' WHERE id = ?", (libro_id,))

        conn.commit()
        conn.close()
        flash("Préstamo registrado con éxito", "success")
        return redirect(url_for("prestamo"))

    libros = conn.execute("SELECT id, titulo FROM libros WHERE disponibilidad = 'Sí'").fetchall()
    conn.close()
    return render_template("nuevo_prestamo.html", libros=libros)


@app.route("/devolver_prestamo/<int:id>", methods=["GET", "POST"])
def devolver_prestamo(id):
    if "username" not in session:
        flash("Debes iniciar sesión para registrar devoluciones", "danger")
        return redirect(url_for("login"))

    conn = get_db_connection()
    prestamo = conn.execute("""
        SELECT p.*, l.titulo AS libro_titulo
        FROM prestamo p
        JOIN libros l ON p.id_libro = l.id
        WHERE p.id = ?
    """, (id,)).fetchone()

    if not prestamo:
        conn.close()
        flash("Préstamo no encontrado", "danger")
        return redirect(url_for("prestamo"))

    if request.method == "POST":
        fecha_devolucion = request.form["fecha_devolucion"]

        # Actualizar préstamo
        conn.execute("UPDATE prestamo SET fecha_devolucion = ? WHERE id = ?", (fecha_devolucion, id))

        # Cambiar disponibilidad del libro a "Sí"
        conn.execute("UPDATE libros SET disponibilidad = 'Sí' WHERE id = ?", (prestamo["id_libro"],))

        conn.commit()
        conn.close()
        flash("Devolución registrada correctamente", "success")
        return redirect(url_for("prestamo"))

    conn.close()
    return render_template("devolver_prestamo.html", prestamo=prestamo)


@app.route("/eliminar_prestamo/<int:id>")
def eliminar_prestamo(id):
    if "username" not in session:
        flash("Debes iniciar sesión para eliminar préstamos", "danger")
        return redirect(url_for("login"))

    conn = get_db_connection()
    conn.execute("DELETE FROM prestamo WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    flash("Préstamo eliminado correctamente", "info")
    return redirect(url_for("prestamo"))


if __name__ == "__main__":
    app.run(debug=True)
