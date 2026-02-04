# Use the official uv image to get the binary
FROM ghcr.io/astral-sh/uv:latest AS uv_bin

# Use a slim Python base
FROM python:3.12-slim

# Copy the uv binary from the official image
COPY --from=uv_bin /uv /uvx /bin/

WORKDIR /app

# Copy only the dependency files first (for layer caching)
COPY pyproject.toml uv.lock ./

# Install dependencies without the project itself
RUN uv sync --frozen --no-dev --no-install-project

COPY main.py .

# Ensure the virtualenv is on the PATH
ENV PATH="/app/.venv/bin:$PATH"

ENTRYPOINT ["python", "main.py"]

CMD ["--workdir", "/projects"]
