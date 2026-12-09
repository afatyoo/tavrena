import os

from dotenv import load_dotenv
from flask import Flask, abort, jsonify, send_from_directory

load_dotenv()

ROOT = os.path.dirname(os.path.abspath(__file__))

# static_folder dimatikan supaya seluruh isi folder proyek tidak ikut terbuka.
# File yang boleh diambil browser diatur satu per satu di route public_file().
app = Flask(__name__, static_folder=None)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-ganti")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
# Di server yang sudah HTTPS, cookie session hanya boleh dikirim lewat HTTPS
# supaya tidak bisa dicuri kalau ada permintaan http biasa.
app.config["SESSION_COOKIE_SECURE"] = os.getenv("SESSION_COOKIE_SECURE", "0") == "1"


@app.get("/")
def index():
    return send_from_directory(ROOT, "index.html")


@app.get("/<path:filename>")
def public_file(filename):
    """Hanya halaman HTML di root dan isi assets/ yang boleh diakses.
    backend/, database/, docs/, dan .env tidak pernah dikirim ke browser."""
    if filename.endswith(".html") and "/" not in filename:
        return send_from_directory(ROOT, filename)
    if filename.startswith("assets/"):
        return send_from_directory(ROOT, filename)
    abort(404)


@app.get("/api/health")
def health():
    from backend.db import query
    try:
        query("SELECT 1 AS ok", one=True)
        db = "terhubung"
    except Exception:
        db = "tidak terhubung"
    return jsonify(status="success", message="Tavrena API berjalan", database=db)


# Halaman error bertema
@app.errorhandler(404)
def handler_404(e):
    return send_from_directory(ROOT, "404.html"), 404


@app.errorhandler(500)
def handler_500(e):
    return send_from_directory(ROOT, "500.html"), 500


# Blueprint API
from backend import (  # noqa: E402
    attachments, auth, bulk, events, messages, notifications, profile, reset,
    tickets, users,
)

app.register_blueprint(auth.bp)
app.register_blueprint(tickets.bp)
app.register_blueprint(messages.bp)
app.register_blueprint(users.bp)
app.register_blueprint(profile.bp)
app.register_blueprint(notifications.bp)
app.register_blueprint(attachments.bp)
app.register_blueprint(reset.bp)
app.register_blueprint(events.bp)
app.register_blueprint(bulk.bp)

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        debug=os.getenv("FLASK_DEBUG") == "1",
    )
