FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends bubblewrap && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE NOTICE ./
COPY src ./src
COPY deploy/docker/container_app.py ./container_app.py
RUN pip install --no-cache-dir uv && uv sync --locked --no-dev --extra api --extra office --extra pdf
RUN useradd --create-home --uid 10001 chunkforge
USER chunkforge
EXPOSE 8000
CMD [".venv/bin/uvicorn", "container_app:factory", "--factory", "--host", "0.0.0.0"]
