# Importamos librería de flask
from flask import Flask, render_template, redirect, request, url_for, session, flash

# Importamos la librería de MySQL para flask
from flask_mysqldb import MySQL

# Importamos librerías para generar un hash y para comprobar que el hash coincida con la contraseña
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True

# Configuración de la conexión
app.config["MYSQL_HOST"] = "localhost"
app.config["MYSQL_USER"] = "root"
app.config["MYSQL_PASSWORD"] = ""
app.config["MYSQL_DB"] = "dbflask"
app.secret_key = "mysecretkey"

mysql = MySQL(app)


@app.route("/")
def home():
    return render_template("login.html")


# REGISTRO DE USUARIOS
@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        nombre = request.form["nombre"]
        apellido_p = request.form["apellido_p"]
        apellido_m = request.form["apellido_m"]
        correo = request.form["correo"]
        password = request.form["password"]

        con = mysql.connection.cursor()

        # Comprobar si el correo ya existe
        con.execute("SELECT id FROM usuarios WHERE correo = %s", (correo,))
        if con.fetchone():
            con.close()
            flash("El correo ya está registrado")
            if session.get("rol") == "administrador":
                return redirect(url_for("admin"))
            return redirect(url_for("registro"))

        # Determinar el rol según quién registra
        if session.get("rol") == "administrador":
            id_rol = request.form.get("id_rol", 2)
        else:
            con.execute("SELECT id_rol FROM roles WHERE nombre = %s", ("usuario",))
            rol = con.fetchone()
            if not rol:
                con.close()
                flash("No se encontró el rol usuario")
                return redirect(url_for("registro"))
            id_rol = rol[0]

        password_hash = generate_password_hash(password)

        con.execute(
            """
            INSERT INTO usuarios
            (nombre, apellido_p, apellido_m, correo, password_hash, id_rol)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (nombre, apellido_p, apellido_m, correo, password_hash, id_rol),
        )

        mysql.connection.commit()
        con.close()

        flash("El usuario fue agregado correctamente")
        if session.get("rol") == "administrador":
            return redirect(url_for("admin"))
        return redirect(url_for("login"))

    return render_template("registro.html")

@app.route('/eliminar/<int:id>', methods=['POST'])
def eliminar_usuario(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "administrador":
        return "Acceso denegado", 403

    cursor = mysql.connection.cursor()
    cursor.execute("DELETE FROM usuarios WHERE id = %s", (id,))
    mysql.connection.commit()
    cursor.close()
    flash('Usuario eliminado correctamente')
    return redirect(url_for('admin'))


@app.route("/editar/<int:id>", methods=["POST"])
def editar_usuario(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "administrador":
        return "Acceso denegado", 403

    nombre = request.form["nombre"]
    apellido_p = request.form["apellido_p"]
    apellido_m = request.form["apellido_m"]
    correo = request.form["correo"]
    id_rol = request.form["id_rol"]
    nueva_password = request.form.get("password", "").strip()

    cursor = mysql.connection.cursor()

    if nueva_password:
        password_hash = generate_password_hash(nueva_password)
        cursor.execute(
            """
            UPDATE usuarios
            SET nombre = %s, apellido_p = %s, apellido_m = %s, correo = %s, password_hash = %s, id_rol = %s
            WHERE id = %s
            """,
            (nombre, apellido_p, apellido_m, correo, password_hash, id_rol, id),
        )
    else:
        cursor.execute(
            """
            UPDATE usuarios
            SET nombre = %s, apellido_p = %s, apellido_m = %s, correo = %s, id_rol = %s
            WHERE id = %s
            """,
            (nombre, apellido_p, apellido_m, correo, id_rol, id),
        )

    mysql.connection.commit()
    cursor.close()

    flash("Usuario actualizado correctamente")
    return redirect(url_for("admin"))


# RUTA DE LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        correo = request.form["correo"]
        password = request.form["password_hash"]

        cursor = mysql.connection.cursor()
        sql = """
            SELECT usuarios.id, usuarios.nombre, usuarios.apellido_p, usuarios.apellido_m,
                   usuarios.correo, usuarios.password_hash, roles.nombre
            FROM usuarios
            INNER JOIN roles ON usuarios.id_rol = roles.id_rol
            WHERE usuarios.correo = %s
        """
        cursor.execute(sql, (correo,))
        usuario = cursor.fetchone()
        cursor.close()

        if usuario and check_password_hash(usuario[5], password):
            session["id_usuario"] = usuario[0]
            session["nombre"] = usuario[1]
            session["rol"] = usuario[6]

            if session["rol"] == "administrador":
                return redirect(url_for("admin"))
            return redirect(url_for("usuario"))

        return render_template("login.html", error="Correo o contraseña incorrectos")

    return render_template("login.html")


# PANEL DE ADMINISTRADOR
@app.route("/admin")
def admin():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "administrador":
        return "Acceso denegado", 403

    con = mysql.connection.cursor()
    con.execute(
        """
        SELECT usuarios.id,
               usuarios.nombre,
               usuarios.apellido_p,
               usuarios.apellido_m,
               usuarios.correo,
               roles.nombre
        FROM usuarios
        INNER JOIN roles ON usuarios.id_rol = roles.id_rol
        """
    )
    conUsuarios = con.fetchall()
    con.close()

    return render_template(
        "administrador.html",
        nombre=session["nombre"],
        listUsers=conUsuarios,
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/usuario")
def usuario():
    if "id_usuario" not in session:
        return redirect(url_for("login"))
    if session.get("rol") != "usuario":
        return "Acceso denegado", 403

    con = mysql.connection.cursor()
    con.execute("SELECT * FROM tb_autos")
    conAutos = con.fetchall()
    con.close()

    return render_template(
        "usuarios.html",
        nombre=session["nombre"],
        listAutos=conAutos,
    )






@app.route('/')
def index():
    con = mysql.connection.cursor()
    con.execute('SELECT * FROM tb_autos')
    conAutos = con.fetchall()
    print(conAutos)
    return render_template('index.html', listAutos = conAutos)

@app.route('/guardar', methods=['POST'])
def guardar():
    if request.method == 'POST':
        marca = request.form['txtMarca']
        modelo = request.form['txtModelo']
        anio = request.form['txtAnio']
        print(marca, modelo, anio)

        """ CONEXION CON LA BD Y EJECUCION  DEL INSERT """
        con = mysql.connection.cursor()
        con.execute(
            'INSERT INTO tb_autos(marca, modelo, anio) VALUES(%s, %s, %s)', (marca, modelo, anio)
            )
        mysql.connection.commit()

    flash('El auto se registro con exito')
    return redirect(url_for('usuario'))

@app.route('/editar/<int:id>')
def editar(id):
    con = mysql.connection.cursor()
    con.execute('SELECT * FROM tb_autos WHERE id=%s', (id,))
    consultarId = con.fetchone()
    con.close()
    return render_template('editarAutos.html', Autos = consultarId)

@app.route("/actualizar-auto/<int:id>", methods=["POST"])
def actualizar_auto(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))
    if session.get("rol") != "usuario":
        return "Acceso denegado", 403

    marca = request.form["txtMarca"]
    modelo = request.form["txtModelo"]
    anio = request.form["txtAnio"]

    con = mysql.connection.cursor()
    con.execute(
        "UPDATE tb_autos SET marca = %s, modelo = %s, anio = %s WHERE id = %s",
        (marca, modelo, anio, id),
    )
    mysql.connection.commit()
    con.close()

    flash("Se actualizo el auto " + marca)
    return redirect(url_for("usuario"))

@app.route("/eliminar-auto/<int:id>", methods=["POST"])
def eliminar_auto(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))
    if session.get("rol") != "usuario":
        return "Acceso denegado", 403

    con = mysql.connection.cursor()
    con.execute("SELECT marca FROM tb_autos WHERE id = %s", (id,))
    auto = con.fetchone()
    marca = auto[0] if auto else ""

    con.execute("DELETE FROM tb_autos WHERE id = %s", (id,))
    mysql.connection.commit()
    con.close()

    flash("Se elimino el auto " + marca)
    return redirect(url_for("usuario"))


if __name__ == "__main__":
    app.run(port=5000, debug=True)