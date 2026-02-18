"""Strategy API endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.strategy import Strategy, StrategyType, StrategyStatus, StrategyPerformance
from app.schemas.strategy import (
    StrategyCreate, StrategyUpdate, StrategyResponse, StrategyPerformanceResponse
)

router = APIRouter()


@router.get("/", response_model=List[StrategyResponse])
async def list_strategies(
    type: Optional[str] = None,
    status: Optional[str] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List all strategies with optional filtering."""
    query = select(Strategy).offset(skip).limit(limit).order_by(Strategy.created_at.desc())
    if type:
        query = query.where(Strategy.type == StrategyType(type))
    if status:
        query = query.where(Strategy.status == StrategyStatus(status))
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{strategy_id}", response_model=StrategyResponse)
async def get_strategy(strategy_id: int, db: AsyncSession = Depends(get_db)):
    """Get a single strategy by ID."""
    result = await db.execute(select(Strategy).where(Strategy.id == strategy_id))
    strategy = result.scalar_one_or_none()
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return strategy


@router.post("/", response_model=StrategyResponse, status_code=201)
async def create_strategy(data: StrategyCreate, db: AsyncSession = Depends(get_db)):
    """Create a new strategy."""
    strategy = Strategy(
        name=data.name,
        type=StrategyType(data.type),
        description=data.description,
        parameters=data.parameters,
        signals_format=data.signals_format,
        source=data.source,
        max_position_size=data.max_position_size,
        risk_per_trade=data.risk_per_trade,
        stop_loss_pct=data.stop_loss_pct,
        take_profit_pct=data.take_profit_pct,
    )
    db.add(strategy)
    await db.flush()

    # Create performance record
    perf = StrategyPerformance(strategy_id=strategy.id)
    db.add(perf)
    await db.flush()

    return strategy


@router.put("/{strategy_id}", response_model=StrategyResponse)
async def update_strategy(
    strategy_id: int, data: StrategyUpdate, db: AsyncSession = Depends(get_db)
):
    """Update a strategy."""
    result = await db.execute(select(Strategy).where(Strategy.id == strategy_id))
    strategy = result.scalar_one_or_none()
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")

    update_data = data.model_dump(exclude_unset=True)
    if "status" in update_data:
        update_data["status"] = StrategyStatus(update_data["status"])

    for key, value in update_data.items():
        setattr(strategy, key, value)

    if "parameters" in update_data:
        strategy.version += 1

    await db.flush()
    return strategy


@router.delete("/{strategy_id}")
async def delete_strategy(strategy_id: int, db: AsyncSession = Depends(get_db)):
    """Delete (archive) a strategy."""
    result = await db.execute(select(Strategy).where(Strategy.id == strategy_id))
    strategy = result.scalar_one_or_none()
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")

    strategy.status = StrategyStatus.ARCHIVED
    await db.flush()
    return {"message": "Strategy archived"}


@router.get("/{strategy_id}/performance", response_model=StrategyPerformanceResponse)
async def get_strategy_performance(strategy_id: int, db: AsyncSession = Depends(get_db)):
    """Get strategy performance metrics."""
    result = await db.execute(
        select(StrategyPerformance).where(StrategyPerformance.strategy_id == strategy_id)
    )
    perf = result.scalar_one_or_none()
    if not perf:
        raise HTTPException(status_code=404, detail="Performance data not found")
    return perf
