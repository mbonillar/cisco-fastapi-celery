# Troubleshooting guide

## API is unavailable

```bash
docker compose ps
docker compose logs api --tail=80
docker compose logs redis --tail=80
```

The HTTP endpoint is intentionally bound to **localhost:8000**. If port 8000 is used, change the host-side port mapping in `compose.yaml` (e.g. `127.0.0.1:8001:8000`).

## Job remains pending

```bash
docker compose logs worker --tail=100
docker compose exec redis redis-cli LLEN network_collection
docker compose exec worker celery -A app.celery_app:celery_app inspect active
```

Check that the worker is started, that its queue name is `network_collection`, and that the API and worker share the same `REDIS_URL`.

## Output files are missing

The worker writes `/data/results/<job_id>/...`, mapped to `./output` on the host. Verify the bind mount is writable. Linux users may need:

```bash
sudo chown -R 10001:10001 output
```

## Real SSH is unreachable

Check the management IPs in `app/inventory.py`, reachability from inside Docker, SSH port 22, credentials, platform driver, and CLI command compatibility. Test one device first. Do not use the documentation-only `192.0.2.x` addresses as real device endpoints.

## Container worker crashes

Check memory limits and worker logs; start with concurrency=1. For slow devices, tune command/connection timeouts. Output files are stored on a host bind mount; Redis task result state expires after one day.

## Full reset

```bash
docker compose down -v
# WARNING: the following command deletes saved command outputs:
# rm -rf output/*
docker compose up --build -d
```

No external dependencies are installed on your laptop beyond Docker/Compose unless you want to run the Python unit tests locally.
