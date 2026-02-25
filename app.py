from flask import Flask, render_template, request, redirect, session
import sqlite3
import datetime
import random
import string
import os

app = Flask(__name__)
app.secret_key = "phantomvault_secret_key"


# ---------------- DATABASE SETUP ----------------
def init_db():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # USERS TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    """)

    # COMPLAINTS TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS complaints(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        case_id TEXT,
        username TEXT,
        category TEXT,
        complaint TEXT,
        status TEXT DEFAULT 'Pending',
        timestamp TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()


# ---------------- CASE ID GENERATOR ----------------
def generate_case_id():
    letters = ''.join(random.choices(string.ascii_uppercase, k=3))
    numbers = ''.join(random.choices(string.digits, k=4))
    return f"PV-{letters}{numbers}"


# ---------------- HOME ----------------
@app.route("/")
def home():
    return redirect("/login")


# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        try:
            conn = sqlite3.connect("database.db")
            cursor = conn.cursor()

            cursor.execute(
                "INSERT INTO users(username,password) VALUES (?,?)",
                (username, password)
            )
            conn.commit()
            conn.close()

            return redirect("/login")

        except:
            return "Username already exists!"

    return render_template("register.html")


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        )
        user = cursor.fetchone()
        conn.close()

        if user:
            session["username"] = username

            # ADMIN LOGIN
            if username == "admin":
                return redirect("/admin")

            # NORMAL USER LOGIN
            return redirect("/dashboard")

        else:
            return "Invalid Login!"

    return render_template("login.html")


# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if "username" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM complaints WHERE username=? ORDER BY id DESC",
        (session["username"],)
    )
    complaints = cursor.fetchall()
    conn.close()

    return render_template(
        "dashboard.html",
        complaints=complaints,
        username=session["username"]
    )


# ---------------- SUBMIT COMPLAINT ----------------
@app.route("/submit", methods=["POST"])
def submit():
    if "username" not in session:
        return redirect("/login")

    category = request.form["category"]
    complaint = request.form["complaint"]

    case_id = generate_case_id()
    timestamp = datetime.datetime.now().strftime("%d-%m-%Y %H:%M")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO complaints(case_id, username, category, complaint, status, timestamp)
        VALUES (?,?,?,?,?,?)
    """, (case_id, session["username"], category, complaint, "Pending", timestamp))

    conn.commit()
    conn.close()

    return redirect("/dashboard")


# ---------------- MY COMPLAINTS PAGE ----------------
@app.route("/my_complaints")
def my_complaints():
    if "username" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM complaints WHERE username=? ORDER BY id DESC",
        (session["username"],)
    )
    complaints = cursor.fetchall()
    conn.close()

    return render_template("my_complaints.html", complaints=complaints)


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ---------------- ADMIN PANEL ----------------
@app.route("/admin")
def admin_panel():
    if "username" not in session or session["username"] != "admin":
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM complaints ORDER BY id DESC")
    complaints = cursor.fetchall()
    conn.close()

    return render_template("admin.html", complaints=complaints)


# ---------------- UPDATE STATUS ----------------
@app.route("/update_status/<int:id>", methods=["POST"])
def update_status(id):
    if "username" not in session or session["username"] != "admin":
        return redirect("/login")

    new_status = request.form["status"]

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE complaints SET status=? WHERE id=?",
        (new_status, id)
    )
    conn.commit()
    conn.close()

    return redirect("/admin")


# ---------------- RUN SERVER ----------------
if __name__ == "__main__":
    app.run(debug=True, port=int(os.environ.get("PORT", 5001)))
