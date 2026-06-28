# VAD System — Security Checklist

## Architecture

- FastAPI app exposing `GET /health` and `WS /ws/vad`
- Accepts raw 16-bit PCM frames (960 bytes @ 16 kHz, 30 ms)
- Returns JSON `{"speech": bool}` per frame
- Runs in Docker on port 8000, bound to `0.0.0.0`

## Critical checks

| Area | What to look for |
|------|------------------|
| WebSocket auth | `/ws/vad` accepts any client with no token, API key, or origin check |
| DoS / resource exhaustion | Unbounded `while True` receive loop; no rate limit, max connections, or frame-per-second cap |
| Input validation | Frame size checked; no max message size, no timeout on idle/hung clients |
| Error disclosure | Exception text may leak internals via logs; JSON errors expose expected frame sizes |
| Network exposure | `0.0.0.0:8000` in Dockerfile — intentional for containers but needs perimeter controls |

## High checks

| Area | What to look for |
|------|------------------|
| Dependencies | `pip install` without version pins in Dockerfile — supply-chain / reproducibility risk |
| Base image | `python:3.10` floating tag — no digest pin |
| Build tools in runtime | `gcc`, `libc6-dev` remain in final image if not multi-stage |
| CORS / middleware | No security headers, no TLS termination guidance |
| Logging | `print()` for connections/errors — may log sensitive metadata in production |

## Medium checks

| Area | What to look for |
|------|------------------|
| Health endpoint | `/health` exposes `vad_mode` — low sensitivity config leak |
| Env parsing | `VAD_MODE = int(os.getenv(...))` — unhandled `ValueError` on bad input |
| Graceful shutdown | No explicit WebSocket close/backpressure handling |

## Recommended mitigations (report only)

- Add WebSocket authentication (JWT, API key, or mTLS behind reverse proxy)
- Rate-limit connections and frames per second per client
- Set `max_size` on WebSocket receives; add idle/read timeouts
- Pin dependency versions and base image digest; use multi-stage Docker build
- Put TLS termination and network policy at ingress (not in app if behind gateway)
- Replace `print` with structured logging; avoid logging raw exception details to clients
