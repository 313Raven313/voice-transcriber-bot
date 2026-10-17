from functools import lru_cache
from urllib.parse import quote
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from app.core.paths import BASE_DIR

class Settings(BaseSettings):
    bot_token: SecretStr
    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = "gemini-3.8-flash"
    database_enabled: bool = False
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "voice_transcriber"
    db_user: str = "postgres"
    db_password: SecretStr = SecretStr("")
    speech_model_size: str = "small"
    speech_device: str = "cpu"
    speech_compute_type: str = "int8"
    max_audio_seconds: int = Field(900, ge=1, le=3600)
    max_pending: int = Field(5, ge=1, le=50)
    allowed_user_ids: str = ""
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", env_file_encoding="utf-8-sig", extra="ignore")
    @property
    def database_url(self):
        return f"postgresql+asyncpg://{quote(self.db_user, safe='')}:{quote(self.db_password.get_secret_value(), safe='')}@{self.db_host}:{self.db_port}/{quote(self.db_name, safe='')}"
    @property
    def allowed_ids(self):
        return {int(x.strip()) for x in self.allowed_user_ids.split(',') if x.strip()}

@lru_cache
def get_settings():
    return Settings()
