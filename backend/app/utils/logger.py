"""Logging utility using loguru."""

import sys
from pathlib import Path
from loguru import logger

from app.config import settings

# Remove default handler
logger.remove()

# Console handler
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | "
           "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
           "<level>{message}</level>",
    level=settings.LOG_LEVEL,
    colorize=True,
)

# File handler
log_path = Path(settings.LOG_FILE)
log_path.parent.mkdir(parents=True, exist_ok=True)

logger.add(
    str(log_path),
    rotation="10 MB",
    retention="30 days",
    compression="gz",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    level=settings.LOG_LEVEL,
)

# Trade-specific log file
logger.add(
    str(log_path.parent / "trades.log"),
    rotation="10 MB",
    retention="90 days",
    format="{time:YYYY-MM-DD HH:mm:ss} | {message}",
    filter=lambda record: "trade" in record["extra"].get("context", ""),
    level="INFO",
)


def get_logger(name: str):
    """Get a named logger instance."""
    return logger.bind(name=name)


def get_trade_logger():
    """Get logger for trade-specific logging."""
    return logger.bind(context="trade")
