import os
import socket
from flask import Flask, jsonify, render_template_string
import redis

app = Flask(__name__)

# Read configuration from environment variables (with sensible defaults)
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
APP_VERSION = os.getenv("APP_VERSION", "unknown")

# Create a Redis client instance
redis_client = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    decode_responses=True,
    socket_connect_timeout=2,
)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Automated Visitor Counter</title>
    <style>
        body {
            font-family: Arial, Helvetica, sans-serif;
            background: #f4f7fb;
            color: #1f2937;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            margin: 0;
        }
        .card {
            background: #ffffff;
            border-radius: 12px;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
            padding: 36px 44px;
            max-width: 480px;
            width: 90%;
            text-align: center;
        }
        h1 {
            margin-top: 0;
            font-size: 1.5rem;
            color: #111827;
        }
        .count {
            font-size: 4rem;
            font-weight: bold;
            color: #2563eb;
            margin: 20px 0;
        }
        .meta {
            background: #f9fafb;
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            padding: 14px;
            font-size: 0.92rem;
            line-height: 1.7;
            margin-bottom: 20px;
        }
        .badge {
            display: inline-block;
            background: #dcfce7;
            color: #166534;
            padding: 4px 10px;
            border-radius: 999px;
            font-weight: bold;
            font-size: 0.85rem;
        }
        button {
            background: #2563eb;
            color: #ffffff;
            border: none;
            padding: 10px 20px;
            border-radius: 8px;
            font-size: 1rem;
            cursor: pointer;
        }
        button:hover {
            background: #1d4ed8;
        }
    </style>
</head>
<body>
    <div class="card">
        <h1>Automated Visitor Counter</h1>
        <p>Total Visits Recorded in Redis:</p>
        <div class="count">{{ count }}</div>
        <div class="meta">
            <div><span class="badge">Redis Connected</span></div>
            <div><strong>App Version:</strong> {{ version }}</div>
            <div><strong>Container Hostname:</strong> {{ hostname }}</div>
        </div>
        <button onclick="window.location.reload()">Refresh Page (+1 Visit)</button>
    </div>
</body>
</html>
"""


@app.route("/")
def index():
    """Increment the visitor counter in Redis and display the web page."""
    try:
        count = redis_client.incr("visitor_count")
        return render_template_string(
            HTML_TEMPLATE,
            count=count,
            version=APP_VERSION,
            hostname=socket.gethostname(),
        )
    except redis.exceptions.RedisError as exc:
        return (
            jsonify(
                {
                    "error": "Could not connect to Redis database.",
                    "details": str(exc),
                }
            ),
            503,
        )


@app.route("/api/count")
def api_count():
    """Return the current visitor count as JSON without incrementing it."""
    try:
        current = redis_client.get("visitor_count")
        count = int(current) if current is not None else 0
        return jsonify(
            {
                "visitor_count": count,
                "version": APP_VERSION,
                "hostname": socket.gethostname(),
            }
        )
    except redis.exceptions.RedisError as exc:
        return jsonify({"error": str(exc)}), 503


@app.route("/health")
def health():
    """Verify that the Flask app can communicate with Redis."""
    try:
        redis_client.ping()
        return (
            jsonify(
                {
                    "status": "healthy",
                    "redis": "connected",
                    "version": APP_VERSION,
                }
            ),
            200,
        )
    except redis.exceptions.RedisError as exc:
        return (
            jsonify(
                {
                    "status": "unhealthy",
                    "redis": "disconnected",
                    "error": str(exc),
                }
            ),
            503,
        )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
