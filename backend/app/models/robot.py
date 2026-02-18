"""Robot database models."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, ForeignKey, Boolean, Enum as SQLEnum
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class RobotType(str, enum.Enum):
    STOCK = "stock"
    OPTIONS = "options"
    MIXED = "mixed"
    WINRATE = "winrate"
    SELF_UPDATING = "self_updating"
    INTRADAY = "intraday"


class RobotState(str, enum.Enum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"
    STOPPED = "stopped"


class Robot(Base):
    __tablename__ = "robots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False, index=True)
    type = Column(SQLEnum(RobotType), nullable=False)
    strategy_id = Column(Integer, ForeignKey("strategies.id"), nullable=True)  # nullable for mixed/winrate
    state = Column(SQLEnum(RobotState), default=RobotState.IDLE)
    is_active = Column(Boolean, default=True)

    # Configuration
    config = Column(JSON, default=dict)
    initial_capital = Column(Float, default=100000.0)
    current_capital = Column(Float, default=100000.0)
    max_daily_trades = Column(Integer, default=50)
    max_position_value = Column(Float, default=50000.0)

    # Intraday settings
    is_intraday = Column(Boolean, default=False)
    intraday_interval_seconds = Column(Integer, default=60)  # Check interval

    # Self-updating settings
    auto_update_enabled = Column(Boolean, default=False)
    update_frequency_hours = Column(Integer, default=24)
    last_strategy_update = Column(DateTime, nullable=True)

    # Winrate settings
    min_win_rate = Column(Float, default=0.5)
    top_n_strategies = Column(Integer, default=3)

    # Timestamps
    last_heartbeat = Column(DateTime, nullable=True)
    last_trade_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    strategy = relationship("Strategy", back_populates="robots")
    trades = relationship("Trade", back_populates="robot")
    positions = relationship("Position", back_populates="robot")
    portfolio = relationship("Portfolio", back_populates="robot", uselist=False)
    mixed_weights = relationship("MixedStrategyWeight", back_populates="robot")
    status_logs = relationship("RobotStatus", back_populates="robot")


class RobotStatus(Base):
    __tablename__ = "robot_status_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    robot_id = Column(Integer, ForeignKey("robots.id"), nullable=False)
    state = Column(SQLEnum(RobotState), nullable=False)
    message = Column(String(500), default="")
    error_detail = Column(String(2000), nullable=True)
    cpu_usage = Column(Float, nullable=True)
    memory_usage = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    robot = relationship("Robot", back_populates="status_logs")
