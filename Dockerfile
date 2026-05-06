FROM postgres:15-bookworm

RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    python3-dev \
    python3-venv \
    gcc \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN python3 -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod +x /app/entrypoint.sh

ENV POSTGRES_USER=dc_user
ENV POSTGRES_PASSWORD=dc_pass_2024
ENV POSTGRES_DB=data_catalog_db
ENV DATABASE_URL=postgresql+asyncpg://dc_user:dc_pass_2024@localhost:5432/data_catalog_db
ENV SYNC_DATABASE_URL=postgresql+psycopg://dc_user:dc_pass_2024@localhost:5432/data_catalog_db
ENV SECRET_KEY=your-secret-key-change-in-production-mvp-only
ENV ALGORITHM=HS256
ENV ACCESS_TOKEN_EXPIRE_MINUTES=480
ENV PYTHONPATH=/app

RUN git init && git config user.email "builder@example.com" && git config user.name "Builder" && git add -A && git commit -m "baseline"

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]
