
# Python runtime
FROM python:3.11-slim

# Install the pinned uv dependency manager
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /uvx /bin/

# Runtime configuration
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/app"

WORKDIR /app

# Install locked dependencies
COPY pyproject.toml uv.lock .python-version ./

RUN uv sync --locked --no-install-project

# Copy application source, database, and tests
COPY README.md ./
COPY src/ ./src/
COPY data/ ./data/
COPY tests/ ./tests/

# Install the project
RUN uv sync --locked

# Create an unprivileged runtime user
RUN groupadd --system appuser \
    && useradd --system --create-home \
       --gid appuser appuser \
    && chown -R appuser:appuser /app

USER appuser

# Streamlit application port
EXPOSE 8501

# Container health verification
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3)" || exit 1

# Launch the Streamlit application
CMD ["python", "-m", "streamlit", "run", "src/app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true", "--browser.gatherUsageStats=false"]
