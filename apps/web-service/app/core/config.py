from pydantic_settings import BaseSettings


class _BaseSettingsWithEnv(BaseSettings):
    model_config = {"env_file": ".env", "extra": "ignore"}


class CommonSettings(_BaseSettingsWithEnv):
    environment: str = "dev"


class WebSettings(_BaseSettingsWithEnv):
    app_name: str = "web服务"
    environment: str = "dev"
    cors_origins: str = ""
    cors_expose_headers: str = ""
    jwt_secret_key: str = ""

    model_config = {"env_prefix": "WEB_"}


class DatabaseSettings(_BaseSettingsWithEnv):
    host: str = ""
    port: int = 5432
    name: str = ""
    user: str = ""
    password: str = ""

    model_config = {"env_prefix": "WEB_DB_"}


class LogSettings(_BaseSettingsWithEnv):
    level: str = "INFO"  # DEBUG / INFO / WARNING / ERROR
    slow_query_threshold: float = 200  # 毫秒

    model_config = {"env_prefix": "LOG_"}


web_settings = WebSettings()

common_settings = CommonSettings()

db_settings = DatabaseSettings()


log_settings = LogSettings()
