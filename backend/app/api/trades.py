"""Trade API endpoints."""

from typing import List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.trade import Trade, TradeStatus, InstrumentType
from app.schemas.trade import TradeResponse
from app.schemas.strategy import TradingSignal, BatchSignals
from app.models.robot import Robot
from app.core.robot_factory import RobotFactory

router = APIRouter()


@router.get("/", response_model=List[TradeResponse])
async def list_trades(
    robot_id: Optional[int] = None,
    symbol: Optional[str] = None,
    status: Optional[str] = None,
    instrument_type: Optional[str] = None,
    days: int = Query(default=30, ge=1, le=365),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
):
    """List trades with filtering."""
    since = datetime.utcnow() - timedelta(days=days)
    query = (
        select(Trade)
        .where(Trade.submitted_at >= since)
        .offset(skip)
        .limit(limit)
        .order_by(Trade.executed_at.desc())
    )
    if robot_id:
        query = query.where(Trade.robot_id == robot_id)
    if symbol:
        query = query.where(Trade.symbol == symbol.upper())
    if status:
        query = query.where(Trade.status == TradeStatus(status))
    if instrument_type:
        query = query.where(Trade.instrument_type == InstrumentType(instrument_type))

    result = await db.execute(query)
    return result.scalars().all()


@router.get("/summary")
async def get_trade_summary(
    days: int = Query(default=30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
):
    """Get trade summary statistics."""
    since = datetime.utcnow() - timedelta(days=days)

    result = await db.execute(
        select(
            func.count(Trade.id).label("total"),
            func.sum(Trade.realized_pnl).label("total_pnl"),
            func.sum(Trade.commission).label("total_commission"),
            func.avg(Trade.realized_pnl).label("avg_pnl"),
        ).where(
            Trade.status == TradeStatus.EXECUTED,
            Trade.executed_at >= since,
        )
    )
    row = result.one()

    wins_result = await db.execute(
        select(func.count(Trade.id)).where(
            Trade.status == TradeStatus.EXECUTED,
            Trade.executed_at >= since,
            Trade.realized_pnl > 0,
        )
    )
    wins = wins_result.scalar() or 0

    return {
        "period_days": days,
        "total_trades": row.total or 0,
        "total_pnl": float(row.total_pnl or 0),
        "total_commission": float(row.total_commission or 0),
        "avg_pnl_per_trade": float(row.avg_pnl or 0),
        "winning_trades": wins,
        "losing_trades": (row.total or 0) - wins,
        "win_rate": wins / row.total if row.total else 0,
    }


@router.post("/execute", response_model=List[TradeResponse])
async def execute_signals(
    data: BatchSignals,
    db: AsyncSession = Depends(get_db),
):
    """Execute trading signals. Used by external systems and n8n."""
    if not data.robot_id:
        raise HTTPException(status_code=400, detail="robot_id is required")

    result = await db.execute(select(Robot).where(Robot.id == data.robot_id))
    robot = result.scalar_one_or_none()
    if not robot:
        raise HTTPException(status_code=404, detail="Robot not found")

    if not robot.is_active:
        raise HTTPException(status_code=400, detail="Robot is not active")

    robot_instance = RobotFactory.create(robot, db)
    trades = await robot_instance.process(data.signals)
    await db.flush()
    return trades


@router.get("/pnl-daily")
async def get_daily_pnl(
    robot_id: Optional[int] = None,
    days: int = Query(default=30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
):
    """Get daily P&L for charting."""
    since = datetime.utcnow() - timedelta(days=days)

    query = select(
        func.date(Trade.executed_at).label("date"),
        func.sum(Trade.realized_pnl).label("pnl"),
        func.count(Trade.id).label("num_trades"),
    ).where(
        Trade.status == TradeStatus.EXECUTED,
        Trade.executed_at >= since,
    ).group_by(func.date(Trade.executed_at)).order_by(func.date(Trade.executed_at))

    if robot_id:
        query = query.where(Trade.robot_id == robot_id)

    result = await db.execute(query)
    rows = result.all()

    cumulative_pnl = 0
    daily_data = []
    for row in rows:
        cumulative_pnl += float(row.pnl or 0)
        daily_data.append({
            "date": str(row.date),
            "pnl": float(row.pnl or 0),
            "cumulative_pnl": cumulative_pnl,
            "num_trades": row.num_trades,
        })

    return daily_data


@router.get("/by-symbol")
async def get_trades_by_symbol(
    days: int = Query(default=30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
):
    """Get trade statistics grouped by symbol."""
    since = datetime.utcnow() - timedelta(days=days)

    result = await db.execute(
        select(
            Trade.symbol,
            func.count(Trade.id).label("num_trades"),
            func.sum(Trade.realized_pnl).label("total_pnl"),
            func.avg(Trade.realized_pnl).label("avg_pnl"),
        ).where(
            Trade.status == TradeStatus.EXECUTED,
            Trade.executed_at >= since,
        ).group_by(Trade.symbol).order_by(func.sum(Trade.realized_pnl).desc())
    )

    return [
        {
            "symbol": row.symbol,
            "num_trades": row.num_trades,
            "total_pnl": float(row.total_pnl or 0),
            "avg_pnl": float(row.avg_pnl or 0),
        }
        for row in result.all()
    ]
