"""
Notes App - a simple Flask web application that stores its data in MySQL.
Built for CSC418 DevOps Assignment 3 (FA23-BDS-051).

Features: register, login, logout, add notes, delete notes.
"""
import os
import time
from functools import wraps

import pymysql
import pymysql.cursors
from flask import Flask, flash, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-me-devops-a3")

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": os.environ.get("DB_USER", "notesuser"),
    "password": os.environ.get("DB_PASSWORD", "notespass"),
    "database": os.environ.get("DB_NAME", "notesdb"),
    "cursorclass": pymysql.cursors.DictCursor,
    "autocommit": True,
}


def get_db():
    """Open one database connection per request."""
    if "db" not in g:
        g.db = pymysql.connect(**DB_CONFIG)
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(retries=30, delay=2):
    """Create the tables. Retries because MySQL may still be starting up."""
    for attempt in range(1, retries + 1):
        try:
            conn = pymysql.connect(**DB_CONFIG)
            with conn.cursor() as cur:
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS users (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        username VARCHAR(50) NOT NULL UNIQUE,
                        password_hash VARCHAR(255) NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )"""
                )
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS notes (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        user_id INT NOT NULL,
                        title VARCHAR(100) NOT NULL,
                        content TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    )"""
                )
            conn.close()
            print("Database is ready.", flush=True)
            return
        except pymysql.MySQLError as err:
            print(f"Waiting for database ({attempt}/{retries}): {err}", flush=True)
            time.sleep(delay)
    raise RuntimeError("Could not connect to the database.")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("notes"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not username or not password or not confirm:
            flash("All fields are required.", "error")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
        elif password != confirm:
            flash("Passwords do not match.", "error")
        else:
            db = get_db()
            with db.cursor() as cur:
                cur.execute("SELECT id FROM users WHERE username = %s", (username,))
                if cur.fetchone():
                    flash("Username already exists.", "error")
                else:
                    cur.execute(
                        "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                        (username, generate_password_hash(password)),
                    )
                    flash("Registration successful. Please log in.", "success")
                    return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("All fields are required.", "error")
        else:
            db = get_db()
            with db.cursor() as cur:
                cur.execute("SELECT id, username, password_hash FROM users WHERE username = %s", (username,))
                user = cur.fetchone()
            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                return redirect(url_for("notes"))
            flash("Invalid username or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.route("/notes", methods=["GET", "POST"])
@login_required
def notes():
    db = get_db()
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        if not title:
            flash("Note title is required.", "error")
        else:
            with db.cursor() as cur:
                cur.execute(
                    "INSERT INTO notes (user_id, title, content) VALUES (%s, %s, %s)",
                    (session["user_id"], title, content),
                )
            flash("Note added successfully.", "success")
            return redirect(url_for("notes"))

    with db.cursor() as cur:
        cur.execute(
            "SELECT id, title, content FROM notes WHERE user_id = %s ORDER BY id DESC",
            (session["user_id"],),
        )
        user_notes = cur.fetchall()
    return render_template("notes.html", notes=user_notes)


@app.route("/notes/<int:note_id>/delete", methods=["POST"])
@login_required
def delete_note(note_id):
    db = get_db()
    with db.cursor() as cur:
        cur.execute("DELETE FROM notes WHERE id = %s AND user_id = %s", (note_id, session["user_id"]))
    flash("Note deleted.", "success")
    return redirect(url_for("notes"))


@app.route("/health")
def health():
    """Used by the Jenkins pipeline to check that the app AND the database are up."""
    try:
        with get_db().cursor() as cur:
            cur.execute("SELECT 1")
        return jsonify(status="OK", database="connected")
    except pymysql.MySQLError:
        return jsonify(status="ERROR", database="disconnected"), 500


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
