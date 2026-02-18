"""Dashboard API endpoints - aggregated data for the frontend UI."""

from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.robot import Robot, RobotState
from app.models.trade import Trade, TradeStatus
from app.models.strategy import Strategy, StrategyPerformance
from app.models.portfolio import Portfolio, PortfolioSnapshot
from app.schemas.trade import DashboardSummary, PortfolioSnapshotResponse, TradeResponse
from app.services.monitoring import monitoring_service
from app.services.scheduler_service import scheduler_service

router = APIRouter()


@router.get("/summary", response_model=DashboardSummary)
async def get_dashboard_summary(db: AsyncSession = Depends(get_db)):
    """Get the main dashboard summary data."""
    # Robots
    total_robots = (await db.execute(select(func.count(Robot.id)))).scalar() or 0
    active_robots = (await db.execute(
        select(func.count(Robot.id)).where(Robot.is_active == True)
    )).scalar() or 0

    # Strategies
    total_strategies = (await db.execute(select(func.count(Strategy.id)))).scalar() or 0

    # Portfolio aggregates
    port_result = await db.execute(
        select(
            func.sum(Portfolio.initial_capital),
            func.sum(Portfolio.total_equity),
            func.sum(Portfolio.total_realized_pnl),
            func.sum(Portfolio.daily_pnl),
        )
    )
    port_row = port_result.one()
    total_capital = float(port_row[0] or 0)
    total_equity = float(port_row[1] or 0)
    total_pnl = float(port_row[2] or 0)
    today_pnl = float(port_row[3] or 0)
    total_return_pct = ((total_equity - total_capital) / total_capital * 100) if total_capital > 0 else 0

    # Trade stats
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_trades = (await db.execute(
        select(func.count(Trade.id)).where(
            Trade.status == TradeStatus.EXECUTED, Trade.executed_at >= today_start
        )
    )).scalar() or 0

    total_trades = (await db.execute(
        select(func.count(Trade.id)).where(Trade.status == TradeStatus.EXECUTED)
    )).scalar() or 0

    winning_trades = (await db.execute(
        select(func.count(Trade.id)).where(
            Trade.status == TradeStatus.EXECUTED, Trade.realized_pnl > 0
        )
    )).scalar() or 0

    losing_trades = (await db.execute(
        select(func.count(Trade.id)).where(
            Trade.status == TradeStatus.EXECUTED, Trade.realized_pnl < 0
        )
    )).scalar() or 0

    win_rate = winning_trades / total_trades if total_trades > 0 else 0

    # Top performers (strategies by PnL)
    top_result = await db.execute(
        select(Strategy.name, StrategyPerformance.total_pnl, StrategyPerformance.win_rate)
        .join(StrategyPerformance, Strategy.id == StrategyPerformance.strategy_id)
        .order_by(StrategyPerformance.total_pnl.desc())
        .limit(5)
    )
    top_performers = [
        {"name": row[0], "pnl": float(row[1] or 0), "win_rate": float(row[2] or 0)}
        for row in top_result.all()
    ]

    # Recent trades
    recent_result = await db.execute(
        select(Trade)
        .where(Trade.status == TradeStatus.EXECUTED)
        .order_by(Trade.executed_at.desc())
        .limit(10)
    )
    recent_trades = recent_result.scalars().all()

    return DashboardSummary(
        total_robots=total_robots,
        active_robots=active_robots,
        total_strategies=total_strategies,
        total_capital=total_capital,
        total_equity=total_equity,
        total_pnl=total_pnl,
        total_return_pct=total_return_pct,
        today_pnl=today_pnl,
        today_trades=today_trades,
        total_trades=total_trades,
        winning_trades=winning_trades,
        losing_trades=losing_trades,
        overall_win_rate=win_rate,
        top_performers=top_performers,
        recent_trades=recent_trades,
    )


@router.get("/equity-curve")
async def get_equity_curve(
    robot_id: Optional[int] = None,
    days: int = Query(default=90, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
):
    """Get equity curve data for charting."""
    since = datetime.utcnow() - timedelta(days=days)
    query = (
        select(PortfolioSnapshot)
        .where(PortfolioSnapshot.snapshot_at >= since)
        .order_by(PortfolioSnapshot.snapshot_at)
    )

    if robot_id:
        # Get the specific robot's portfolio
        port_result = await db.execute(
            select(Portfolio.id).where(Portfolio.robot_id == robot_id)
        )
        portfolio_id = port_result.scalar()
        if portfolio_id:
            query = query.where(PortfolioSnapshot.portfolio_id == portfolio_id)

    result = await db.execute(query)
    snapshots = result.scalars().all()

    return [
        {
            "date": s.snapshot_at.isoformat(),
            "equity": s.total_equity,
            "cash": s.cash,
            "market_value": s.market_value,
            "daily_pnl": s.daily_pnl,
            "cumulative_return": s.cumulative_return_pct,
            "drawdown": s.drawdown_pct,
        }
        for s in snapshots
    ]


@router.get("/system-status")
async def get_system_status(db: AsyncSession = Depends(get_db)):
    """Get real-time system status."""
    status = await monitoring_service.get_system_status(db)

    # Add scheduler info
    status["scheduled_jobs"] = scheduler_service.get_jobs_info()

    return status
