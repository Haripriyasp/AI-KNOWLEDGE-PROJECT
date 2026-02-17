from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import pandas as pd
from werkzeug.security import generate_password_hash, check_password_hash

# ---------------- APP SETUP ----------------
app = Flask(__name__)
app.secret_key = "super_secret_key_123"

# ---------------- LOAD DATASET ----------------
data = pd.read_csv("dataset.csv")

# ---------------- DATABASE INIT ----------------
def init_db():
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()

    # Users table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    # History table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            search_term TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

# ---------------- DATABASE CONNECTION ----------------
def get_db():
    conn = sqlite3.connect("users.db")
    conn.row_factory = sqlite3.Row
    return conn

# ---------------- LOGIN ----------------
@app.route("/", methods=["GET", "POST"])
def login():

    if "user" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username=?", (username,))
        user = cur.fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user"] = username
            return redirect(url_for("dashboard"))
        else:
            return render_template("login.html",
                                   error="Invalid username or password")

    return render_template("login.html")

# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        hashed_password = generate_password_hash(password)

        conn = get_db()
        cur = conn.cursor()

        try:
            cur.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, hashed_password)
            )
            conn.commit()
            conn.close()
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            conn.close()
            return render_template("register.html",
                                   error="Username already exists")

    return render_template("register.html")

# ---------------- DASHBOARD ----------------
@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():

    if "user" not in session:
        return redirect(url_for("login"))

    recommendations = []
    message = ""

    if request.method == "POST":
        interest = request.form["interest"]
        interest_lower = interest.lower()

        # 🔹 STORE SEARCH IN HISTORY TABLE
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO history (username, search_term) VALUES (?, ?)",
            (session["user"], interest)
        )
        conn.commit()
        conn.close()

        # 🔹 FILTER DATASET
        filtered = data[
            data["topic"].str.lower().str.contains(interest_lower)
        ]

        if filtered.empty:
            message = "No results found for your search."

        for _, row in filtered.iterrows():

            if row["topic"].lower() == interest_lower:
                confidence = 98
            else:
                confidence = 90

            recommendations.append({
                "topic": row["topic"],
                "resource": row["resource_type"],
                "link": row["resource_link"],
                "confidence": confidence
            })

    return render_template("index.html",
                           username=session["user"],
                           recommendations=recommendations,
                           message=message)

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ---------------- RUN ----------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True)