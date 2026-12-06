from pydantic_settings import BaseSettings


class _BaseSettingsWithEnv(BaseSettings):
    model_config = {"env_file": ".env", "extra": "ignore"}


class _CommonSettings(_BaseSettingsWithEnv):
    environment: str = "dev"


class _WebSettings(_BaseSettingsWithEnv):
    app_name: str = "web服务"
    environment: str = "dev"
    cors_origins: str = ""
    cors_expose_headers: str = ""

    model_config = {"env_prefix": "WEB_"}


class _DatabaseSettings(_BaseSettingsWithEnv):
    host: str = ""
    port: int = 5432
    name: str = ""
    user: str = ""
    password: str = ""

    model_config = {"env_prefix": "WEB_DB_"}


web_settings = _WebSettings()

common_settings = _CommonSettings()

db_settings = _DatabaseSettings()
