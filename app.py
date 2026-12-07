import os

from dotenv import load_dotenv
from flask import Flask, jsonify, send_from_directory

load_dotenv()

app = Flask(__name__, static_folder=".", static_url_path="")
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-ganti")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


@app.get("/")
def index():
    return send_from_directory(".", "index.html")


@app.get("/api/health")
def health():
    from backend.db import query
    try:
        query("SELECT 1 AS ok", one=True)
        db = "terhubung"
    except Exception:
        db = "tidak terhubung"
    return jsonify(status="success", message="Tavrena API berjalan", database=db)


# Blueprint API didaftarkan di bawah (auth, tickets, messages, users)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8000")), debug=os.getenv("FLASK_DEBUG") == "1")
