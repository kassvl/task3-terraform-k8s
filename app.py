import os
import time

import psycopg2
from flask import Flask, redirect, render_template, request, url_for

app = Flask(__name__)

DATABASE_URL = os.environ.get("DATABASE_URL")

# Render provides one DATABASE_URL; local Docker runs use the separate DB_* variables.
if DATABASE_URL:
    DB_CONFIG = psycopg2.extensions.parse_dsn(DATABASE_URL)
else:
    DB_CONFIG = {
        "host": os.environ.get("DB_HOST", "localhost"),
        "port": int(os.environ.get("DB_PORT", "5432")),
        "dbname": os.environ.get("DB_NAME", "tasksdb"),
        "user": os.environ.get("DB_USER", "postgres"),
        "password": os.environ.get("DB_PASSWORD", "postgres"),
    }


def get_connection(retries=10, delay=2):
    """Connect to PostgreSQL, retrying while the database container starts up."""
    for attempt in range(1, retries + 1):
        try:
            return psycopg2.connect(**DB_CONFIG)
        except psycopg2.OperationalError:
            if attempt == retries:
                raise
            time.sleep(delay)


def init_db():
    with get_connection() as conn, conn.cursor() as cur:
        # Workers and replicas all run this at startup; CREATE TABLE IF NOT EXISTS
        # is not safe under concurrency, so serialize it with an advisory lock
        # that is released when the transaction ends.
        cur.execute("SELECT pg_advisory_xact_lock(7364201)")
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id SERIAL PRIMARY KEY,
                title TEXT NOT NULL,
                done BOOLEAN NOT NULL DEFAULT FALSE,
                created_at TIMESTAMP NOT NULL DEFAULT NOW()
            )
            """
        )


@app.route("/")
def index():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT version()")
        db_version = cur.fetchone()[0].split(",")[0]
        cur.execute("SELECT id, title, done, created_at FROM tasks ORDER BY id")
        tasks = cur.fetchall()
    return render_template(
        "index.html",
        tasks=tasks,
        db_version=db_version,
        db_host=DB_CONFIG.get("host", "unknown"),
        app_host=os.environ.get("HOSTNAME", "local"),
    )


@app.route("/add", methods=["POST"])
def add_task():
    title = request.form.get("title", "").strip()
    if title:
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("INSERT INTO tasks (title) VALUES (%s)", (title,))
    return redirect(url_for("index"))


@app.route("/toggle/<int:task_id>", methods=["POST"])
def toggle_task(task_id):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE tasks SET done = NOT done WHERE id = %s", (task_id,))
    return redirect(url_for("index"))


@app.route("/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
    return redirect(url_for("index"))


@app.route("/health")
def health():
    with get_connection(retries=1) as conn, conn.cursor() as cur:
        cur.execute("SELECT 1")
    return {"status": "ok", "database": "connected"}


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
