"""Robot Pydantic schemas."""

from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from app.schemas.strategy import MixedStrategyWeightCreate


class RobotCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    type: str = Field(..., pattern="^(stock|options|mixed|winrate|self_updating|intraday)$")
    strategy_id: Optional[int] = None
    config: Dict[str, Any] = {}
    initial_capital: float = 100000.0
    max_daily_trades: int = 50
    max_position_value: float = 50000.0

    # Intraday
    is_intraday: bool = False
    intraday_interval_seconds: int = 60

    # Self-updating
    auto_update_enabled: bool = False
    update_frequency_hours: int = 24

    # Winrate
    min_win_rate: float = 0.5
    top_n_strategies: int = 3

    # For mixed robots
    mixed_weights: Optional[List[MixedStrategyWeightCreate]] = None


class RobotUpdate(BaseModel):
    name: Optional[str] = None
    strategy_id: Optional[int] = None
    is_active: Optional[bool] = None
    config: Optional[Dict[str, Any]] = None
    max_daily_trades: Optional[int] = None
    max_position_value: Optional[float] = None
    is_intraday: Optional[bool] = None
    intraday_interval_seconds: Optional[int] = None
    auto_update_enabled: Optional[bool] = None
    min_win_rate: Optional[float] = None
    top_n_strategies: Optional[int] = None


class RobotResponse(BaseModel):
    id: int
    name: str
    type: str
    strategy_id: Optional[int]
    state: str
    is_active: bool
    config: Dict[str, Any]
    initial_capital: float
    current_capital: float
    max_daily_trades: int
    max_position_value: float
    is_intraday: bool
    intraday_interval_seconds: int
    auto_update_enabled: bool
    min_win_rate: float
    top_n_strategies: int
    last_heartbeat: Optional[datetime]
    last_trade_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RobotStatusResponse(BaseModel):
    id: int
    robot_id: int
    state: str
    message: str
    error_detail: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class RobotDetailResponse(RobotResponse):
    """Extended robot response with portfolio and recent trades."""
    portfolio_value: Optional[float] = None
    total_pnl: Optional[float] = None
    num_positions: int = 0
    today_trades: int = 0
