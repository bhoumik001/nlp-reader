from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # Application
    APP_NAME: str = "NLP Reader"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Authentication / JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    CORS_ORIGINS: List[str] = [
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "https://nlp-reader-1.onrender.com",
        ]

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./nlp_reader.db"

    # NLP
    SUPPORTED_LANGUAGES: List[str] = ["en", "hi", "zh", "ja", "ru"]
    FREE_REQUESTS_PER_HOUR: int = 10
    PAID_REQUESTS_PER_HOUR: int = 1000
    MAX_TEXT_LENGTH: int = 5000

    # Groq
    GROQ_API_KEY: str = ""

    # Stripe
    STRIPE_SECRET_KEY: str = ""
    STRIPE_PUBLISHABLE_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""

    # Frontend
    FRONTEND_URL: str = "https://nlp-reader-1.onrender.com"

    # Pydantic Settings configuration
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()