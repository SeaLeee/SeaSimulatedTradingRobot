"""Portfolio database models."""

from datetime import datetime
from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.database import Base


class Portfolio(Base):
    __tablename__ = "portfolios"

    id = Column(Integer, primary_key=True, autoincrement=True)
    robot_id = Column(Integer, ForeignKey("robots.id"), unique=True, nullable=False)

    # Capital
    initial_capital = Column(Float, default=100000.0)
    cash = Column(Float, default=100000.0)
    total_market_value = Column(Float, default=0.0)
    total_equity = Column(Float, default=100000.0)

    # P&L
    total_realized_pnl = Column(Float, default=0.0)
    total_unrealized_pnl = Column(Float, default=0.0)
    total_commission = Column(Float, default=0.0)
    daily_pnl = Column(Float, default=0.0)

    # Performance
    total_return_pct = Column(Float, default=0.0)
    max_drawdown = Column(Float, default=0.0)
    peak_equity = Column(Float, default=100000.0)

    # Stats
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    robot = relationship("Robot", back_populates="portfolio")
    snapshots = relationship("PortfolioSnapshot", back_populates="portfolio")


class PortfolioSnapshot(Base):
    """Daily snapshots of portfolio for charting."""
    __tablename__ = "portfolio_snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id"), nullable=False)

    total_equity = Column(Float, default=0.0)
    cash = Column(Float, default=0.0)
    market_value = Column(Float, default=0.0)
    daily_pnl = Column(Float, default=0.0)
    daily_return_pct = Column(Float, default=0.0)
    cumulative_return_pct = Column(Float, default=0.0)
    drawdown_pct = Column(Float, default=0.0)
    num_positions = Column(Integer, default=0)
    num_trades_today = Column(Integer, default=0)

    snapshot_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    portfolio = relationship("Portfolio", back_populates="snapshots")
