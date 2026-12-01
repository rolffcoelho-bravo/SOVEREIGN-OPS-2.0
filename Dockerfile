# ============================================================================
#  SOVEREIGN-OPS 2.0 — DARP Research API
#  Multi-stage build: install deps → copy source → slim runtime image
# ============================================================================
FROM python:3.12-slim AS base

# Prevent Python from writing .pyc and enable unbuffered stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# System deps for scipy/numpy wheel building (if needed)
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        build-essential \
        libgfortran5 && \
    rm -rf /var/lib/apt/lists/*

# ---------------------------------------------------------------------------
#  Stage 1: dependency installer
# ---------------------------------------------------------------------------
FROM base AS deps

WORKDIR /build

# Install uv for fast, locked dependency resolution
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy only dependency files first (layer caching)
COPY pyproject.toml uv.lock ./

# Install production dependencies into a virtual environment
RUN uv venv /opt/venv && \
    VIRTUAL_ENV=/opt/venv uv sync --locked --no-dev --no-install-project

# ---------------------------------------------------------------------------
#  Stage 2: application
# ---------------------------------------------------------------------------
FROM base AS app

# Non-root user for security
RUN groupadd --gid 1000 darp && \
    useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash darp

WORKDIR /app

# Copy virtual environment from deps stage
COPY --from=deps /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" \
    VIRTUAL_ENV="/opt/venv"

# Copy application source and essential files
COPY src/ ./src/
COPY pyproject.toml uv.lock ./
COPY DATASET_REGISTRY.json ./
COPY configs/ ./configs/

# Install the project itself into the venv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
RUN uv sync --locked --no-dev

# Copy health-check script
COPY docker/healthcheck.sh /usr/local/bin/healthcheck.sh
RUN chmod +x /usr/local/bin/healthcheck.sh

# Drop to non-root
USER darp

# Expose the API port
EXPOSE 8000

# Health check — hits the liveness endpoint every 30s
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["/usr/local/bin/healthcheck.sh"]

# Run the DARP API server
# --workers=1: research mode, single-process for reproducibility
# --host=0.0.0.0: listen on all interfaces inside the container
CMD ["uvicorn", "sovereign_ops.api:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "1", \
     "--log-level", "info", \
     "--access-log"]
