from flask import Flask, render_template, request, redirect, session, url_for
import sqlite3

app = Flask(__name__)
app.secret_key = "123456789"


def init_db():
    with sqlite3.connect("database.db") as conn:
        c = conn.cursor()
        c.execute("""CREATE TABLE IF NOT EXISTS usuarios (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        nombre TEXT NOT NULL,
                        email TEXT UNIQUE NOT NULL,
                        password TEXT NOT NULL
                    )""")
        c.execute("""CREATE TABLE IF NOT EXISTS pedidos (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        usuario_id INTEGER,
                        producto TEXT,
                        ingredientes TEXT,
                        FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
                    )""")
        conn.commit()


@app.route("/")
def index():
    if "usuario" in session:
        return render_template("hamburguesas.html", usuario=session["usuario"])
    return redirect("/login")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        with sqlite3.connect("database.db") as conn:
            c = conn.cursor()
            c.execute("SELECT * FROM usuarios WHERE email=? AND password=?", (email, password))
            user = c.fetchone()
        if user:
            session["usuario"] = user[1]  
            session["usuario_id"] = user[0]
            return redirect("/")
        return "Credenciales incorrectas"
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")



@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        nombre = request.form["nombre"]
        email = request.form["email"]
        password = request.form["password"]
        with sqlite3.connect("database.db") as conn:
            c = conn.cursor()
            try:
                c.execute("INSERT INTO usuarios (nombre,email,password) VALUES (?,?,?)",
                          (nombre, email, password))
                conn.commit()
                return redirect("/login")
            except:
                return "El email ya está registrado"
    return render_template("register.html")


@app.route("/pedido", methods=["POST"])
def pedido():
    if "usuario_id" not in session:
        return redirect("/login")
        
    # 1. CAPTURA DE DATOS
    # Datos de la Comida (se guardan en DB)
    producto = request.form["producto"]
    ingredientes = request.form.getlist("ingredientes")
    ingredientes_str = ", ".join(ingredientes)

    # Datos de Envío (NO se guardan en DB, solo para WhatsApp)
    try:
        colonia = request.form["colonia"]
        calle = request.form["calle"]
        entre_calles = request.form["entre_calles"]
        referencias = request.form["referencias"]
    except KeyError:
        return "Faltan campos de dirección para completar el pedido. Asegúrate de agregarlos al HTML."


    # 2. GUARDAR EN LA BASE DE DATOS (Solo producto e ingredientes)
    with sqlite3.connect("database.db") as conn:
        c = conn.cursor()
        # Se mantiene la inserción original: solo producto e ingredientes
        c.execute("INSERT INTO pedidos (usuario_id, producto, ingredientes) VALUES (?,?,?)",
                  (session["usuario_id"], producto, ingredientes_str))
        conn.commit()


    # 3. CONSTRUCCIÓN Y ENVÍO DEL MENSAJE DE WHATSAPP (Todos los datos)
    mensaje = (
        f"¡Hola! Soy {session['usuario']} y quiero hacer un pedido.\n\n"
        f"  *Pedido:*\n"
        f"  - {producto} con: {ingredientes_str}\n\n"
        f"  *Datos de Envío:*\n"
        f"  - *Colonia:* {colonia}\n"
        f"  - *Calle y Número:* {calle}\n"
        f"  - *Entre Calles:* {entre_calles}\n"
        f"  - *Referencias:* {referencias}\n\n"
        f"¡Gracias!"
    )

    whatsapp_url = f"https://wa.me/529232061425?text={mensaje.replace(' ', '%20').replace('\n', '%0A')}"
    
    return redirect(whatsapp_url)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
