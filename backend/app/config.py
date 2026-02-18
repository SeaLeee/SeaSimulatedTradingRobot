"""Application configuration."""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./trading_robot.db"

    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_SECRET_KEY: str = "dev-secret-key"

    # Market Data
    EODHD_API_KEY: Optional[str] = None
    ALPHA_VANTAGE_API_KEY: Optional[str] = None
    POLYGON_API_KEY: Optional[str] = None
    PREFERRED_DATA_SOURCE: str = "yfinance"

    # LLM
    OPENAI_API_KEY: Optional[str] = None
    LLM_MODEL: str = "gpt-4"

    # n8n
    N8N_WEBHOOK_SECRET: str = "n8n-secret"
    N8N_BASE_URL: str = "http://localhost:5678"

    # Scheduler
    SCHEDULER_TIMEZONE: str = "US/Eastern"
    MARKET_OPEN_HOUR: int = 9
    MARKET_OPEN_MINUTE: int = 30
    MARKET_CLOSE_HOUR: int = 16
    MARKET_CLOSE_MINUTE: int = 0

    # Trading
    INITIAL_CAPITAL: float = 100000.0
    COMMISSION_RATE: float = 0.001
    SLIPPAGE_RATE: float = 0.0005

    # Monitoring
    ALERT_EMAIL: Optional[str] = None
    ALERT_WEBHOOK_URL: Optional[str] = None

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/trading_robot.log"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
