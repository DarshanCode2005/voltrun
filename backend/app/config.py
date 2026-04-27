from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://voltrun:voltrun@localhost:5432/voltrun"
    slack_webhook_url: str = ""
    ssh_key_path: str = "/keys/id_rsa"


settings = Settings()
