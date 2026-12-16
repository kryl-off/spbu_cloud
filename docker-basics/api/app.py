import os
import psycopg2
from flask import Flask, jsonify, request

app = Flask(__name__)


def get_conn():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "db"),
        port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ.get("DB_NAME", "notes"),
        user=os.environ.get("DB_USER", "notes"),
        password=os.environ.get("DB_PASSWORD", "notes"),
    )


@app.route("/notes", methods=["GET"])
def list_notes():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, text, created_at FROM notes ORDER BY id")
            rows = cur.fetchall()
    return jsonify([
        {"id": r[0], "text": r[1], "created_at": r[2].isoformat()}
        for r in rows
    ])


@app.route("/notes", methods=["POST"])
def create_note():
    data = request.get_json(silent=True) or {}
    text = data.get("text")
    if not text:
        return jsonify({"error": "text is required"}), 400
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO notes (text) VALUES (%s) RETURNING id, text, created_at",
                (text,),
            )
            row = cur.fetchone()
        conn.commit()
    return jsonify({"id": row[0], "text": row[1], "created_at": row[2].isoformat()}), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
