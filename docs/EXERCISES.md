# Hands-on exercises

## Exercise 1 — Basic request

Open http://localhost:8000/docs and POST `/jobs` with:

```json
{"command": "show interface status", "devices": ["switch01", "switch02", "switch03"]}
```

Copy the returned `job_id`. GET `/jobs/{job_id}` repeatedly. Identify `pending`, `running`, and `completed` states. Look in `output/<job_id>/`.

## Exercise 2 — Submit three independent jobs

```bash
curl -s -X POST http://localhost:8000/jobs -H 'Content-Type: application/json' \
  -d '{"command":"show running-config","devices":["switch01","switch02","switch03","switch04"]}'
curl -s -X POST http://localhost:8000/jobs -H 'Content-Type: application/json' \
  -d '{"command":"show ip interface brief","devices":["switch05","switch06"]}'
curl -s -X POST http://localhost:8000/jobs -H 'Content-Type: application/json' \
  -d '{"command":"show ip ospf neighbor","devices":["switch07","switch08"]}'
```

Question: Why do all responses return immediately instead of waiting for SSH to finish?

## Exercise 3 — Understand concurrency

Edit `compose.yaml` worker `--concurrency=2` to `--concurrency=1`, then run:

```bash
docker compose up -d --force-recreate worker
```

Submit 12 devices. Observe how long they take and compare with concurrency=2. Try `docker compose up -d --scale worker=3` to see multi-container parallelism. Worker names must be distinct for the Celery inspect command to show each correctly; Compose-generated hostnames normally are.

## Exercise 4 — Backlog and failure

Stop the workers with `docker compose stop worker`, submit a job, and observe `pending` states and Redis queue length. Restart workers (`docker compose start worker`) and watch the queue drain. Do not run `docker compose down -v` unless you intend to erase Redis data.

## Exercise 5 — Request validation

Submit `configure terminal` or `unknown-switch` and confirm the API returns HTTP 422. Examine `app/schemas.py` and `app/inventory.py`.

## Exercise 6 — Architecture improvements

Extend the project with a second queue for long-running configuration commands; add a Postgres job history database; implement API authentication/authorization; add a device-specific lock; add an FTPS/SFTP upload worker, passing file paths rather than full outputs over Redis.
