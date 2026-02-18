"""Strategy database models."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class StrategyType(str, enum.Enum):
    STOCK = "stock"
    OPTIONS = "options"
    MIXED = "mixed"


class StrategyStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ARCHIVED = "archived"


class Strategy(Base):
    __tablename__ = "strategies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False, index=True)
    type = Column(SQLEnum(StrategyType), nullable=False)
    description = Column(Text, default="")
    parameters = Column(JSON, default=dict)  # Strategy parameters in JSON
    signals_format = Column(JSON, default=dict)  # Expected signal format
    status = Column(SQLEnum(StrategyStatus), default=StrategyStatus.ACTIVE)
    source = Column(String(100), default="manual")  # manual, n8n, self_updating
    version = Column(Integer, default=1)
    max_position_size = Column(Float, default=10000.0)
    risk_per_trade = Column(Float, default=0.02)
    stop_loss_pct = Column(Float, nullable=True)
    take_profit_pct = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    performance = relationship("StrategyPerformance", back_populates="strategy", uselist=False)
    robots = relationship("Robot", back_populates="strategy")
    mixed_weights = relationship("MixedStrategyWeight", back_populates="strategy",
                                 foreign_keys="MixedStrategyWeight.strategy_id")


class StrategyPerformance(Base):
    __tablename__ = "strategy_performance"

    id = Column(Integer, primary_key=True, autoincrement=True)
    strategy_id = Column(Integer, ForeignKey("strategies.id"), unique=True, nullable=False)
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    win_rate = Column(Float, default=0.0)
    total_pnl = Column(Float, default=0.0)
    avg_pnl_per_trade = Column(Float, default=0.0)
    max_drawdown = Column(Float, default=0.0)
    sharpe_ratio = Column(Float, default=0.0)
    profit_factor = Column(Float, default=0.0)
    avg_win = Column(Float, default=0.0)
    avg_loss = Column(Float, default=0.0)
    max_consecutive_wins = Column(Integer, default=0)
    max_consecutive_losses = Column(Integer, default=0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    strategy = relationship("Strategy", back_populates="performance")


class MixedStrategyWeight(Base):
    __tablename__ = "mixed_strategy_weights"

    id = Column(Integer, primary_key=True, autoincrement=True)
    robot_id = Column(Integer, ForeignKey("robots.id"), nullable=False)
    strategy_id = Column(Integer, ForeignKey("strategies.id"), nullable=False)
    weight = Column(Float, nullable=False, default=1.0)  # Weight for this strategy
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    strategy = relationship("Strategy", back_populates="mixed_weights")
    robot = relationship("Robot", back_populates="mixed_weights")
