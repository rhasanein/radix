# The results server (api/main.py), ready for a host such as Railway.
#
# Mount a volume at /data. The image has no /data of its own on purpose:
# without the volume the server can't open its file and says so, instead of
# writing results to a disk that is thrown away at the next deploy.
FROM python:3.13-slim
RUN pip install --no-cache-dir "uv>=0.11,<0.12"
WORKDIR /app

# the exact versions in uv.lock; the server doesn't use radix/ itself
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --extra api
COPY api ./api

ENV PATH="/app/.venv/bin:$PATH" RADIX_DB=/data/results.db
# the host picks the port and passes it in PORT
CMD exec uvicorn api.main:app --host 0.0.0.0 --port "${PORT:-8000}"
