# ESMAEEL AI GOLD SCALPER - Python Webhook Backend

## Render settings
- Language: Python 3
- Build Command: `pip install -r requirements.txt`
- Start Command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
- Root Directory: leave empty when these files are in the repository root.

## Files
- `app.py`: FastAPI webhook receiver and event storage
- `requirements.txt`: Python dependencies

## Endpoints
- `GET /` service status
- `GET /health` health check
- `POST /webhook` receives JSON events
- `GET /events` recent events
- `GET /stats` event counts
- `GET /learning/report` preliminary data-collection report

## Security
After the first successful deployment, add a Render environment variable:
- Key: `WEBHOOK_SECRET`
- Value: a long random secret

The Pine alert JSON must include the same `token` value, or send it in an `X-Webhook-Token` header (TradingView alert messages generally use the JSON-body option).

Do not share the secret publicly or paste it into chat.

## Important storage note
This starter uses SQLite for initial connection testing. A Render Free instance does not provide a persistent disk, so local database contents may be lost when the service restarts or redeploys. Before relying on long-term learning data, connect a managed persistent database (for example PostgreSQL) and migrate storage.

## Important integration note
This receiver accepts JSON objects and stores them. The Pine Script alert payload still needs to be matched to the event schema, including a stable `event_key` for each trade and matching close/outcome events. This starter is a receiver and logger, not an autonomous AI or a validated learning engine.
