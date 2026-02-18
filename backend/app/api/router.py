"""Main API router - aggregates all route modules."""

from fastapi import APIRouter

from app.api.strategies import router as strategies_router
from app.api.robots import router as robots_router
from app.api.trades import router as trades_router
from app.api.market_data import router as market_data_router
from app.api.webhook import router as webhook_router
from app.api.dashboard import router as dashboard_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(strategies_router, prefix="/strategies", tags=["Strategies"])
api_router.include_router(robots_router, prefix="/robots", tags=["Robots"])
api_router.include_router(trades_router, prefix="/trades", tags=["Trades"])
api_router.include_router(market_data_router, prefix="/market", tags=["Market Data"])
api_router.include_router(webhook_router, prefix="/webhook", tags=["n8n Webhooks"])
api_router.include_router(dashboard_router, prefix="/dashboard", tags=["Dashboard"])
