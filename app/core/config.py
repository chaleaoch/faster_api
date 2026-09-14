from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "FastAPI MySQL User Demo"
    create_tables_on_startup: bool = True
    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "fasterapi"
    mysql_password: SecretStr = SecretStr("change-me")
    mysql_database: str = "fasterapi"
    redis_url: str = "redis://127.0.0.1:6379/0"
    redis_user_cache_ttl_seconds: int = Field(default=60, ge=1)
    redis_online_article_cache_ttl_seconds: int = Field(default=60, ge=1)
    redis_connect_timeout_seconds: float = Field(default=0.5, gt=0)
    redis_socket_timeout_seconds: float = Field(default=0.5, gt=0)
    access_token_secret: SecretStr = SecretStr("change-me-access-token-32-bytes!")
    access_token_ttl_seconds: int = Field(default=86400, ge=1)
    refresh_token_ttl_seconds: int = Field(default=604800, ge=1)

    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername="mysql+aiomysql",
            username=self.mysql_user,
            password=self.mysql_password.get_secret_value(),
            host=self.mysql_host,
            port=self.mysql_port,
            database=self.mysql_database,
            query={"charset": "utf8mb4"},
        )
