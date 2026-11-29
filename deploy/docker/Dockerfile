FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE NOTICE ./
COPY src ./src
RUN pip install --no-cache-dir uv && uv sync --locked --no-dev --extra api --extra office --extra pdf
RUN useradd --create-home --uid 10001 chunkforge
USER chunkforge
EXPOSE 8000
CMD [".venv/bin/chunkforge", "serve", "--host", "0.0.0.0"]
