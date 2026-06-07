# Birla Backend Gateway

Unified backend for integrating all CCTV analytics folders and exposing a single API surface to the frontend.

## Folder Structure

- `app/main.py`: FastAPI entrypoint
- `app/routes/`: Per-module routes (`helmet`, `fire_smoke`, `intrusion`, `speed`, `violence`)
- `app/clients/`: HTTP proxy client for module services
- `app/schemas/`: Shared response models
- `app/config/settings.py`: Module-to-folder mapping and module service URLs

## Run

```powershell
cd "d:\ML Projects\demo\birla\backend"
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## API Endpoints

- `GET /health`
- `GET /api/modules`
- `GET /api/modules/folders`
- `GET /api/helmet/health`
- `GET /api/helmet/events`
- `GET /api/helmet/cameras`
- `GET /api/fire-smoke/health`
- `GET /api/fire-smoke/events`
- `GET /api/fire-smoke/cameras`
- `GET /api/intrusion/health`
- `GET /api/intrusion/events`
- `GET /api/intrusion/cameras`
- `GET /api/speed/health`
- `GET /api/speed/events`
- `GET /api/speed/cameras`
- `GET /api/violence/health`
- `GET /api/violence/events`
- `GET /api/violence/cameras`
- `GET /api/snapshots/{module}/snapshots` - List all snapshots for a module
- `GET /api/snapshots/{module}/snapshots/{filename}` - Get a specific snapshot
- `GET /api/snapshots/{module}/snapshots-latest` - Get the most recent snapshot
- `GET /api/snapshots/violence/crowd-snapshots` - List all crowd violence snapshots
- `GET /api/snapshots/violence/crowd-snapshots-latest` - Get most recent crowd violence snapshot

## Important

This gateway assumes each analytics folder runs as an HTTP service on:

- Helmet: `http://127.0.0.1:8101`
- Fire/Smoke: `http://127.0.0.1:8102`
- Intrusion: `http://127.0.0.1:8103`
- Speed: `http://127.0.0.1:8104`
- Violence: `http://127.0.0.1:8105`

Violence module now uses one folder (`VIOLENCE-10.147.31.175`) with two script-based streams:

- `test.py` (main stream)
- `crowd_violence.py` (crowd stream)

If your modules use different ports, update `app/config/settings.py`.

## Folder Diagnostics

This backend now validates each analytics source folder locally and includes folder diagnostics in:

- `GET /api/modules`
- `GET /api/modules/folders`
- `GET /api/<module>/health`

Diagnostics include folder existence, script list, script count, and known artifact directories (for example `fire_alerts`, `intrusions`, `uploads`, `roi`, `model`, `MODEL`).
