import os
import json
import sqlite3
import hashlib
from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse

APP_NAME = "ESMAEEL AI GOLD SCALPER"
DB_PATH = os.getenv("DB_PATH", "gold_scalper.db")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")

app = FastAPI(title=APP_NAME, version="1.0.0")


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_key TEXT UNIQUE,
                event_type TEXT,
                symbol TEXT,
                timeframe TEXT,
                received_at TEXT NOT NULL,
                payload TEXT NOT NULL
            )
        """)
        conn.commit()


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def root():
    return {"service": APP_NAME, "status": "online", "message": "Webhook server is running"}


@app.get("/health")
def health():
    return {"status": "ok", "service": APP_NAME}


@app.post("/webhook")
async def webhook(request: Request):
    raw = await request.body()
    try:
        payload: Dict[str, Any] = json.loads(raw.decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=400, detail="Request body must be valid JSON")

    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="JSON body must be an object")

    # Optional shared-secret check. Configure WEBHOOK_SECRET in Render later.
    if WEBHOOK_SECRET:
        supplied = request.headers.get("X-Webhook-Token") or str(payload.get("token", ""))
        if supplied != WEBHOOK_SECRET:
            raise HTTPException(status_code=401, detail="Invalid webhook token")

    event_type = str(payload.get("event", payload.get("type", "unknown")))[:80]
    symbol = str(payload.get("symbol", ""))[:40]
    timeframe = str(payload.get("timeframe", payload.get("tf", "")))[:20]
    event_key = payload.get("event_key") or payload.get("trade_id") or payload.get("id")

    if not event_key:
        # Deterministic fallback prevents identical payloads from being inserted repeatedly.
        event_key = hashlib.sha256(raw).hexdigest()

    received_at = datetime.now(timezone.utc).isoformat()

    try:
        with db() as conn:
            cur = conn.execute(
                """INSERT OR IGNORE INTO events
                   (event_key, event_type, symbol, timeframe, received_at, payload)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (str(event_key), event_type, symbol, timeframe, received_at,
                 json.dumps(payload, ensure_ascii=False))
            )
            conn.commit()
            inserted = cur.rowcount == 1
    except sqlite3.Error as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}")

    return {
        "ok": True,
        "inserted": inserted,
        "event_key": str(event_key),
        "event_type": event_type,
        "received_at": received_at
    }


@app.get("/events")
def events(limit: int = 50):
    limit = max(1, min(limit, 500))
    with db() as conn:
        rows = conn.execute(
            "SELECT id, event_key, event_type, symbol, timeframe, received_at, payload "
            "FROM events ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [
        {
            "id": r["id"],
            "event_key": r["event_key"],
            "event_type": r["event_type"],
            "symbol": r["symbol"],
            "timeframe": r["timeframe"],
            "received_at": r["received_at"],
            "payload": json.loads(r["payload"])
        } for r in rows
    ]


@app.get("/stats")
def stats():
    with db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        by_type = conn.execute(
            "SELECT event_type, COUNT(*) AS count FROM events GROUP BY event_type"
        ).fetchall()
    return {
        "total_events": total,
        "by_event_type": {r["event_type"]: r["count"] for r in by_type}
    }


@app.get("/learning/report")
def learning_report():
    # Initial reporting endpoint. Strategy learning will be added after the
    # Pine payload schema and trade lifecycle have been matched and tested.
    with db() as conn:
        rows = conn.execute(
            "SELECT event_type, payload FROM events ORDER BY id DESC LIMIT 1000"
        ).fetchall()

    counts = {}
    for row in rows:
        counts[row["event_type"]] = counts.get(row["event_type"], 0) + 1

    return {
        "status": "data_collection",
        "message": "Events are being collected. Validated trade outcomes are required before learning recommendations.",
        "recent_event_counts": counts,
        "events_reviewed": len(rows)
    }
