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

uv publish ^
--publish-url https://pypi.cnb.cool/joaquinzhou/lemon/-/packages/simple ^
--username cnb ^
--password bfTHydcurfk21540Ax6fpzj7Tpe ^
web-service/dist/\*
