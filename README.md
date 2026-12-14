# 项目使用uv管理

## 下载uv

### On macOS and Linux.

curl -LsSf https://astral.sh/uv/install.sh | sh

### On Windows.

powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

### With pip.

pip install uv

## 同步依赖

uv sync --all-packages

## 进入虚拟环境

### windows

.venv\Scripts\activate

## VSCode Code Runner 配置

```json
"python": "uv run"
```

## 构建与发布

### 构建

uv build

### 发布到 PyPI

uv publish

### 指定 token（推荐用环境变量）

UV_PUBLISH_TOKEN=pypi-xxxxx uv publish

### 发布到私有仓库

```bash
uv publish ^
    --publish-url https://pypi.cnb.cool/joaquinzhou/lemon/-/packages/simple ^
    --username 用户名 ^
    --password  密码 ^
    web-service/dist/*
```

# Docker

## 安装wsl

```bash
winget install --id Microsoft.WSL -e
```

## 启用wsl组件

```bash
dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart
```

## 安装docker-desktop

## 运行pg16 & pgadmin & web-service

```bash
docker run -d ^
  --name pg16 ^
  -e POSTGRES_USER=admin ^
  -e POSTGRES_PASSWORD=123123 ^
  -p 5432:5432 ^
  -v "{电脑上存放PostgreSQL数据的绝对路径}:/var/lib/postgresql/data" ^
  postgres:16

```

```bash
docker run -d ^
  --name pgadmin4 ^
  -e PGADMIN_DEFAULT_EMAIL=admin@qq.com ^
  -e PGADMIN_DEFAULT_PASSWORD=123123 ^
  -p 5050:80 ^
  dpage/pgadmin4
```

```bash
docker network create service-net
docker network connect service-net pg16

docker run -d --name web-service \
 --network service-net \
 -p 9090:8080 \
 -e WEB_APP_NAME=web服务 \
 -e WEB_CORS_ORIGINS='*' \
 -e WEB_CORS_EXPOSE_HEADERS=X-Process-Time \
 -e WEB_JWT_SECRET_KEY=8f7e1a2b3c4d5e6f7a8b9c0d1e2f3a4b \
 -e WEB_DB_HOST=pg16 \
 -e WEB_DB_PORT=5432 \
 -e WEB_DB_NAME=web_db \
 -e WEB_DB_USER=admin \
 -e WEB_DB_PASSWORD=123123 \
 -e LOG_LEVEL=DEBUG \
 -e LOG_SLOW_QUERY_THRESHOLD=200 \
 --restart unless-stopped \
 --memory=512m \
 --cpus=1 \
 web-service:latest

```
