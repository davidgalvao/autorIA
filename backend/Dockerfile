# backend/Dockerfile
# Python 3.12 + FastAPI (imagem base slim; o runtime usa python3 do container)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Dependências do sistema (curl usado pelo healthcheck)
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Dependências Python
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Código da aplicação
COPY src ./src
COPY .env .env

# Porta vinculada apenas ao loopback via docker-compose (127.0.0.1:8000:8000)
EXPOSE 8000

CMD ["python", "-m", "uvicorn", "src.main:app", "--host", "127.0.0.1", "--port", "8000"]
