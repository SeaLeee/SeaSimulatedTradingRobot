"""Strategy Pydantic schemas."""

from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class StrategyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    type: str = Field(..., pattern="^(stock|options|mixed)$")
    description: str = ""
    parameters: Dict[str, Any] = {}
    signals_format: Dict[str, Any] = {}
    source: str = "manual"
    max_position_size: float = 10000.0
    risk_per_trade: float = 0.02
    stop_loss_pct: Optional[float] = None
    take_profit_pct: Optional[float] = None


class StrategyUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    status: Optional[str] = None
    max_position_size: Optional[float] = None
    risk_per_trade: Optional[float] = None
    stop_loss_pct: Optional[float] = None
    take_profit_pct: Optional[float] = None


class StrategyResponse(BaseModel):
    id: int
    name: str
    type: str
    description: str
    parameters: Dict[str, Any]
    signals_format: Dict[str, Any]
    status: str
    source: str
    version: int
    max_position_size: float
    risk_per_trade: float
    stop_loss_pct: Optional[float]
    take_profit_pct: Optional[float]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class StrategyPerformanceResponse(BaseModel):
    strategy_id: int
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    total_pnl: float
    avg_pnl_per_trade: float
    max_drawdown: float
    sharpe_ratio: float
    profit_factor: float
    avg_win: float
    avg_loss: float
    max_consecutive_wins: int
    max_consecutive_losses: int
    updated_at: datetime

    class Config:
        from_attributes = True


class MixedStrategyWeightCreate(BaseModel):
    strategy_id: int
    weight: float = Field(..., gt=0.0, le=1.0)


class MixedStrategyWeightResponse(BaseModel):
    id: int
    robot_id: int
    strategy_id: int
    weight: float
    created_at: datetime

    class Config:
        from_attributes = True


# Signal format that external systems (n8n) send
class TradingSignal(BaseModel):
    """Standard format for incoming trading signals."""
    strategy_name: Optional[str] = None
    strategy_id: Optional[int] = None
    symbol: str
    action: str = Field(..., pattern="^(buy|sell|buy_to_open|sell_to_close|sell_to_open|buy_to_close)$")
    instrument_type: str = Field(default="stock", pattern="^(stock|call|put)$")
    quantity: int = Field(..., gt=0)
    order_type: str = Field(default="market", pattern="^(market|limit|stop|stop_limit)$")
    limit_price: Optional[float] = None
    stop_price: Optional[float] = None

    # Options fields
    strike_price: Optional[float] = None
    expiry_date: Optional[str] = None  # YYYY-MM-DD format

    # Risk management
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None

    # Metadata
    signal_source: str = "manual"
    notes: str = ""
    timestamp: Optional[datetime] = None


class BatchSignals(BaseModel):
    """Batch of trading signals."""
    robot_id: Optional[int] = None
    signals: List[TradingSignal]
    source: str = "n8n"
