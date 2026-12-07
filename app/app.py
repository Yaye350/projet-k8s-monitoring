import os, time, random
import psycopg2
from flask import Flask, jsonify, request, Response
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)
VERSION = os.getenv("APP_VERSION", "v1")

DB = dict(
    host=os.getenv("DB_HOST", "postgres"),
    dbname=os.getenv("DB_NAME", "appdb"),
    user=os.getenv("DB_USER", "appuser"),
    password=os.getenv("DB_PASSWORD", "changeme"),
    connect_timeout=3,
)

REQS = Counter("http_requests_total", "Total requêtes HTTP", ["method", "endpoint", "status"])
LAT = Histogram("http_request_duration_seconds", "Durée des requêtes", ["endpoint"])

def get_conn():
    return psycopg2.connect(**DB)

def init_db():
    for _ in range(30):
        try:
            with get_conn() as c, c.cursor() as cur:
                cur.execute("CREATE TABLE IF NOT EXISTS tasks (id SERIAL PRIMARY KEY, title TEXT NOT NULL)")
            return
        except Exception:
            time.sleep(2)

@app.before_request
def start_timer():
    request._t = time.time()

@app.after_request
def record(resp):
    if request.url_rule and request.path != "/metrics":
        ep = request.url_rule.rule
        LAT.labels(ep).observe(time.time() - request._t)
        REQS.labels(request.method, ep, resp.status_code).inc()
    return resp

@app.route("/healthz")
def healthz():
    return "ok", 200

@app.route("/ready")
def ready():
    try:
        with get_conn() as c, c.cursor() as cur:
            cur.execute("SELECT 1")
        return "ready", 200
    except Exception:
        return "db unavailable", 503

@app.route("/version")
def version():
    return jsonify(version=VERSION, pod=os.getenv("HOSTNAME"))

@app.route("/tasks", methods=["GET", "POST"])
def tasks():
    with get_conn() as c, c.cursor() as cur:
        if request.method == "POST":
            cur.execute("INSERT INTO tasks(title) VALUES (%s) RETURNING id",
                        (request.json.get("title", "sans titre"),))
            return jsonify(id=cur.fetchone()[0]), 201
        cur.execute("SELECT id, title FROM tasks ORDER BY id DESC LIMIT 50")
        return jsonify([{"id": r[0], "title": r[1]} for r in cur.fetchall()])

@app.route("/random")
def rnd():
    time.sleep(random.uniform(0, 0.5))
    if random.random() < 0.1:
        return "erreur simulée", 500
    return "ok"

@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)

init_db()
