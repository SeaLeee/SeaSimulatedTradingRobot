"""Market data API endpoints."""

from typing import Optional
from fastapi import APIRouter, Query

from app.services.market_data import market_data_service

router = APIRouter()


@router.get("/price/{symbol}")
async def get_current_price(
    symbol: str,
    instrument_type: str = "stock",
    strike: Optional[float] = None,
    expiry: Optional[str] = None,
):
    """Get current price for a symbol."""
    price = await market_data_service.get_current_price(
        symbol.upper(), instrument_type, strike, expiry
    )
    if price is None:
        return {"symbol": symbol, "price": None, "error": "Price not available"}
    return {"symbol": symbol.upper(), "price": price, "instrument_type": instrument_type}


@router.get("/history/{symbol}")
async def get_historical_data(
    symbol: str,
    days: int = Query(default=30, ge=1, le=365),
    interval: str = Query(default="1d", pattern="^(1d|1wk|1mo|5m|15m|1h)$"),
):
    """Get historical price data."""
    data = await market_data_service.get_historical_data(symbol.upper(), days, interval)
    return {"symbol": symbol.upper(), "interval": interval, "data": data}
