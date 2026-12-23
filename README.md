# Cisco FastAPI + Redis + Celery lab

Learn asynchronous network automation with **no Cisco credentials required**. The default device adapter simulates 12 Cisco switches; later switch to Netmiko SSH.

## Requirements

- Docker Engine + Docker Compose v2 (`docker compose`)
- `curl` (optional; FastAPI Swagger UI also works)

## Quick start

```bash
cp .env.example .env    # sample .env already included in the archive
mkdir -p output
# Bind-mounted output is written by the non-root container user (UID 10001).
# On Linux, grant that UID access (e.g. sudo chown -R 10001:10001 output).
docker compose up --build -d
docker compose ps
curl http://localhost:8000/health
curl http://localhost:8000/devices
```

Open **http://localhost:8000/docs** to view and try interactive API operations.

## Submit your first job

```bash
curl -sS -X POST http://localhost:8000/jobs \
  -H 'Content-Type: application/json' \
  -d '{"command":"show interface status","devices":["switch01","switch02","switch03","switch04"]}'
```

Example response (job ID will differ):

```json
{"job_id":"b16e...", "status":"queued", "total_devices":4, "status_url":"/jobs/b16e..."}
```

Inspect `GET http://localhost:8000/jobs/YOUR_JOB_ID` and check files in `output/YOUR_JOB_ID/`. With default mock delay 2 seconds and concurrency 2, four device tasks take about two waves, plus orchestration overhead.

## Key concepts

- `api` receives HTTP requests and publishes one Celery task **per device**.
- `redis` stores pending broker messages, Celery result states, and a small job manifest.
- `worker` consumes messages and runs the mock/SSH adapter.
- Output is stored per job and device in `./output` via a bind mount.
- Workers can be scaled with `docker compose up -d --scale worker=3`; each retains its own `--concurrency` setting.

## Study guide

1. [Workflow and architecture](docs/WORKFLOW.md)
2. [Guided hands-on exercises](docs/EXERCISES.md)
3. [How to switch to real Cisco SSH](docs/REAL_SSH.md)
4. [Troubleshooting](docs/TROUBLESHOOTING.md)

## Project structure

```text
├── app/
│   ├── main.py         # FastAPI /jobs, /devices, /health
│   ├── schemas.py      # Pydantic request validation + command allowlist
│   ├── celery_app.py   # Celery broker and Redis result backend
│   ├── tasks.py        # One task per Cisco device
│   ├── devices.py      # Mock output / Netmiko SSH adapter
│   ├── inventory.py    # Approved device names and platforms
│   ├── storage.py      # Atomic output file storage
│   └── config.py       # Environment settings
├── docs/               # Lessons, exercises, migration instructions
├── tests/              # Unit tests
├── output/             # Result files (mounted into both containers)
├── compose.yaml        # API, Redis, worker
├── Dockerfile
├── pyproject.toml
├── .env.example
└── .env                # Local-only lab defaults; do NOT commit
```

## Tests (with uv locally)

```bash
uv sync --extra dev
uv run pytest -q
```

## Stop / clean up

```bash
docker compose down       # stop containers, keep Redis named volume
docker compose down -v    # ALSO delete stored Redis data
```

## Limitations by design

- No user authentication or authorization: API listens only on `127.0.0.1`.
- Redis job manifests and result states expire after 24 hours (subject to Redis data survival).
- File results stay on the host until you remove them.
- Shared local output directory is for one Docker host, not a multi-node distributed filesystem.
- No automatic retries, global SSH semaphore, or durable transaction between manifest creation and task publication.
- No FTP/SFTP by default; integrate later after core concepts are understood.

Use this lab on devices you administer and only with authorized read-only commands.
