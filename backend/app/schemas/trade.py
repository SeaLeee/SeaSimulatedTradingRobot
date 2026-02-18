"""Trade Pydantic schemas."""

from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel


class TradeResponse(BaseModel):
    id: int
    robot_id: int
    strategy_id: Optional[int]
    symbol: str
    action: str
    instrument_type: str
    order_type: str
    quantity: int
    price: float
    limit_price: Optional[float]
    stop_price: Optional[float]
    strike_price: Optional[float]
    expiry_date: Optional[date]
    option_premium: Optional[float]
    status: str
    commission: float
    slippage: float
    total_cost: float
    realized_pnl: float
    pnl_percentage: float
    stop_loss: Optional[float]
    take_profit: Optional[float]
    signal_source: str
    notes: str
    submitted_at: datetime
    executed_at: Optional[datetime]
    closed_at: Optional[datetime]

    class Config:
        from_attributes = True


class PositionResponse(BaseModel):
    id: int
    robot_id: int
    symbol: str
    instrument_type: str
    quantity: int
    avg_entry_price: float
    current_price: float
    market_value: float
    cost_basis: float
    strike_price: Optional[float]
    expiry_date: Optional[date]
    unrealized_pnl: float
    unrealized_pnl_pct: float
    realized_pnl: float
    stop_loss: Optional[float]
    take_profit: Optional[float]
    opened_at: datetime
    last_updated: datetime

    class Config:
        from_attributes = True


class PortfolioResponse(BaseModel):
    id: int
    robot_id: int
    initial_capital: float
    cash: float
    total_market_value: float
    total_equity: float
    total_realized_pnl: float
    total_unrealized_pnl: float
    total_commission: float
    daily_pnl: float
    total_return_pct: float
    max_drawdown: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PortfolioSnapshotResponse(BaseModel):
    id: int
    portfolio_id: int
    total_equity: float
    cash: float
    market_value: float
    daily_pnl: float
    daily_return_pct: float
    cumulative_return_pct: float
    drawdown_pct: float
    num_positions: int
    num_trades_today: int
    snapshot_at: datetime

    class Config:
        from_attributes = True


class DashboardSummary(BaseModel):
    total_robots: int = 0
    active_robots: int = 0
    total_strategies: int = 0
    total_capital: float = 0.0
    total_equity: float = 0.0
    total_pnl: float = 0.0
    total_return_pct: float = 0.0
    today_pnl: float = 0.0
    today_trades: int = 0
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    overall_win_rate: float = 0.0
    top_performers: List[dict] = []
    recent_trades: List[TradeResponse] = []
    equity_curve: List[PortfolioSnapshotResponse] = []
