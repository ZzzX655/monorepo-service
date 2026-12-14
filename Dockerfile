FROM python:3.14-slim AS builder

WORKDIR /app

RUN pip install uv -i https://mirrors.aliyun.com/pypi/simple/
ENV UV_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple


COPY . .

RUN uv sync --frozen --no-dev --no-editable --all-packages



FROM python:3.14-slim

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv

ENV PATH="app/.venv/bin:$PATH"

CMD ["uvicorn", "web-service.main:app", "--host", "0.0.0.0", "--port", "8080"]