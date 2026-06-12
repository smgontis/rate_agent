FROM python:3.13-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml .
RUN pip install --no-cache-dir uv && uv pip install --system --no-cache .

COPY . .

EXPOSE 8123

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8123"]
