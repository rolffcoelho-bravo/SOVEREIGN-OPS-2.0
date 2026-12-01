#!/usr/bin/env bash
# SOVEREIGN-OPS health check — used by Docker HEALTHCHECK instruction.
# Hits the liveness probe; exits 0 on HTTP 200, 1 otherwise.
set -euo pipefail

exec python -c "
import urllib.request, sys
try:
    r = urllib.request.urlopen('http://127.0.0.1:8000/health/live', timeout=4)
    sys.exit(0 if r.status == 200 else 1)
except Exception:
    sys.exit(1)
"
