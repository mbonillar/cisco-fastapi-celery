# Workflow, from HTTP request to output file

## Components: what each does

| Component | Responsibility | What it does NOT do |
|---|---|---|
| FastAPI (`api` container) | HTTP validation, job submission, polling | Does not open SSH sessions |
| Redis (`redis` container) | Celery broker, task-result backend, job manifests | Does not execute Python tasks |
| Celery (`worker` container) | Executes each device's task | Does not handle client HTTP requests |
| `app/devices.py` | Mock device or Netmiko SSH adapter | Does not queue jobs |
| `app/storage.py` | Persists each output as a file | Does not authenticate users |
| Docker Compose | Starts services, gives DNS names and shared volumes | Does not autoscale workers |

## Sequence diagram

```mermaid
sequenceDiagram
    actor User
    participant API as FastAPI
    participant R as Redis
    participant W as Celery worker
    participant D as Cisco / simulated device
    participant F as Output volume
    User->>API: POST /jobs (command + device names)
    API->>API: Validate command and inventory names
    API->>R: Save job manifest and task IDs
    loop One per device
        API->>R: Publish Celery task
    end
    API-->>User: 202 Accepted + job_id
    W->>R: Consume queued task
    W->>D: Execute show command (mock or SSH)
    D-->>W: Output text
    W->>F: Save job/device output file
    W->>R: Record SUCCESS and file path
    User->>API: GET /jobs/{job_id}
    API->>R: Read manifest and task states
    API-->>User: Counts and per-device status
```

## Queue vs execution concurrency

- `worker --concurrency=2` runs at most two tasks at once *in that worker container*.
- `--prefetch-multiplier=1` reduces ahead-of-time task reservations; it is not a global concurrency limit.
- `docker compose up --scale worker=3` creates 3 worker containers, **up to 6 concurrent tasks**.
- Redis holds messages; it does not determine how many SSH connections open.
- This lab uses one shared queue for all three command types. Jobs can interleave; user fairness is not guaranteed.

## One API request vs one device task

`POST /jobs` creates one **job** with N **tasks**. Each Celery task handles one device. A job is complete when all its tasks succeed or fail. Results are tracked by Celery IDs, while the manifest maps the HTTP job ID to those task IDs.

## Where data is stored

- Broker messages: Redis database 0, queue `network_collection`.
- Task states and results: Redis database 0, Celery result backend; expire after 24h.
- Job manifest: Redis `lab:job:<uuid>` with 24h TTL.
- Text files: `./output/<job_id>/<device>_<command>.txt` on the host.

This is a learning architecture: Redis is a volatile job index and not a permanent job history. A production design uses PostgreSQL for durable audit history, identity, and job state.

## Inspect live execution

```bash
docker compose logs -f worker
docker compose exec redis redis-cli LLEN network_collection
docker compose exec redis redis-cli KEYS 'lab:job:*'
docker compose exec worker celery -A app.celery_app:celery_app inspect active
docker compose exec worker celery -A app.celery_app:celery_app inspect reserved
```

`LLEN` is the waiting list length, not an exact count of outstanding tasks: workers may already have reserved or acknowledged messages.
