# Transition from mock devices to real Cisco SSH

**Do not enable SSH mode until devices and authorization are provided.**

1. Edit `app/inventory.py` and replace the RFC 5737 documentation IP addresses (`192.0.2.x`) with reachable management IPs. Adjust `device_type` to `cisco_ios` or `cisco_nxos` as appropriate.
2. Set `DEVICE_MODE=ssh` in `.env`.
3. Supply `DEVICE_USERNAME` and `DEVICE_PASSWORD` through `.env` *for lab use only*. Never commit `.env`. Use a secrets manager / Docker secrets for a more secure deployment.
4. Rebuild and recreate both API and worker: `docker compose up --build -d`.
5. Test one read-only device and one command first. Confirm results and logs.

```bash
curl -s -X POST http://localhost:8000/jobs \
  -H 'Content-Type: application/json' \
  -d '{"command":"show running-config","devices":["switch01"]}'
```

## Important differences from mock mode

- SSH authentication, reachability, host-key validation, device CLI paging, and device command syntax matter.
- Netmiko normally accepts SSH host keys automatically unless configured otherwise. **For production, validate SSH host keys rather than relying on permissive defaults.**
- IOS / NX-OS command variants may differ (`show interface status` is not universal). Tailor commands per platform before actual deployment.
- `show running-config` may contain secrets: use authorized accounts, access control, encrypted storage, retention rules, and output redaction where appropriate.
- A container must have network reachability to device management IPs and TCP port 22. Container DNS service names (`redis`) work inside Compose, but IP reachability to physical devices is environment dependent.
- Do not expose this lab's unauthenticated API beyond localhost. Add identity, authorization, rate limiting, TLS, and audit logs before production use.
