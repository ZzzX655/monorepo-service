FROM python:3.14-slim AS builder

WORKDIR /app

RUN pip install uv -i https://mirrors.aliyun.com/pypi/simple/
ENV UV_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple


COPY pyproject.toml uv.lock ./
COPY packages/duyi-utils ./packages/duyi-utils
COPY apps/web-service ./apps/web-service
COPY .env ./

RUN uv sync --frozen --no-dev --no-editable --all-packages



FROM python:3.14-slim

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/apps/web-service/alembic.ini /app/apps/web-service/alembic.ini
COPY --from=builder /app/apps/web-service/migrations /app/apps/web-service/migrations


ENV PATH="/app/.venv/bin:$PATH"

CMD ["sh", "-c", "alembic -c apps/web-service/alembic.ini upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8080"]