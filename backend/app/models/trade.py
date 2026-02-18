"""Trade and Position database models."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Enum as SQLEnum, Date
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class TradeAction(str, enum.Enum):
    BUY = "buy"
    SELL = "sell"
    BUY_TO_OPEN = "buy_to_open"
    SELL_TO_CLOSE = "sell_to_close"
    SELL_TO_OPEN = "sell_to_open"
    BUY_TO_CLOSE = "buy_to_close"


class InstrumentType(str, enum.Enum):
    STOCK = "stock"
    CALL = "call"
    PUT = "put"


class OrderType(str, enum.Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class TradeStatus(str, enum.Enum):
    PENDING = "pending"
    EXECUTED = "executed"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"


class Trade(Base):
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, autoincrement=True)
    robot_id = Column(Integer, ForeignKey("robots.id"), nullable=False)
    strategy_id = Column(Integer, ForeignKey("strategies.id"), nullable=True)

    # Trade details
    symbol = Column(String(20), nullable=False, index=True)
    action = Column(SQLEnum(TradeAction), nullable=False)
    instrument_type = Column(SQLEnum(InstrumentType), nullable=False)
    order_type = Column(SQLEnum(OrderType), default=OrderType.MARKET)
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)  # Execution price
    limit_price = Column(Float, nullable=True)
    stop_price = Column(Float, nullable=True)

    # Options-specific
    strike_price = Column(Float, nullable=True)
    expiry_date = Column(Date, nullable=True)
    option_premium = Column(Float, nullable=True)
    implied_volatility = Column(Float, nullable=True)
    delta = Column(Float, nullable=True)
    gamma = Column(Float, nullable=True)
    theta = Column(Float, nullable=True)
    vega = Column(Float, nullable=True)

    # Execution details
    status = Column(SQLEnum(TradeStatus), default=TradeStatus.PENDING)
    commission = Column(Float, default=0.0)
    slippage = Column(Float, default=0.0)
    total_cost = Column(Float, default=0.0)  # price * quantity + commission + slippage

    # P&L
    realized_pnl = Column(Float, default=0.0)
    pnl_percentage = Column(Float, default=0.0)

    # Risk management
    stop_loss = Column(Float, nullable=True)
    take_profit = Column(Float, nullable=True)

    # Metadata
    signal_source = Column(String(100), default="manual")  # manual, n8n, strategy
    notes = Column(String(1000), default="")

    # Timestamps
    signal_time = Column(DateTime, nullable=True)  # When signal was generated
    submitted_at = Column(DateTime, default=datetime.utcnow)
    executed_at = Column(DateTime, nullable=True)
    closed_at = Column(DateTime, nullable=True)

    # Relationships
    robot = relationship("Robot", back_populates="trades")


class Position(Base):
    __tablename__ = "positions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    robot_id = Column(Integer, ForeignKey("robots.id"), nullable=False)
    symbol = Column(String(20), nullable=False, index=True)
    instrument_type = Column(SQLEnum(InstrumentType), nullable=False)

    # Position details
    quantity = Column(Integer, default=0)
    avg_entry_price = Column(Float, default=0.0)
    current_price = Column(Float, default=0.0)
    market_value = Column(Float, default=0.0)
    cost_basis = Column(Float, default=0.0)

    # Options-specific
    strike_price = Column(Float, nullable=True)
    expiry_date = Column(Date, nullable=True)

    # P&L
    unrealized_pnl = Column(Float, default=0.0)
    unrealized_pnl_pct = Column(Float, default=0.0)
    realized_pnl = Column(Float, default=0.0)

    # Risk
    stop_loss = Column(Float, nullable=True)
    take_profit = Column(Float, nullable=True)

    # Timestamps
    opened_at = Column(DateTime, default=datetime.utcnow)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    robot = relationship("Robot", back_populates="positions")
