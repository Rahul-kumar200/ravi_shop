from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    secret_key: str = "change-me-in-production-use-long-random-string"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24
    mongodb_uri: str
    mongodb_database: str = "stationery_shop"

    class Config:
        env_file = ".env"


settings = Settings()
