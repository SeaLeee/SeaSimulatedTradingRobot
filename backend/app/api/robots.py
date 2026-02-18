"""Robot API endpoints."""

from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.robot import Robot, RobotType, RobotState
from app.models.trade import Trade, Position
from app.models.portfolio import Portfolio
from app.models.strategy import MixedStrategyWeight
from app.schemas.robot import (
    RobotCreate, RobotUpdate, RobotResponse, RobotDetailResponse
)
from app.schemas.trade import PositionResponse, PortfolioResponse
from app.core.robot_factory import RobotFactory
from app.services.scheduler_service import scheduler_service

router = APIRouter()


@router.get("/", response_model=List[RobotResponse])
async def list_robots(
    type: Optional[str] = None,
    active_only: bool = False,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List all robots."""
    query = select(Robot).offset(skip).limit(limit).order_by(Robot.created_at.desc())
    if type:
        query = query.where(Robot.type == RobotType(type))
    if active_only:
        query = query.where(Robot.is_active == True)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{robot_id}", response_model=RobotDetailResponse)
async def get_robot(robot_id: int, db: AsyncSession = Depends(get_db)):
    """Get a single robot with details."""
    result = await db.execute(select(Robot).where(Robot.id == robot_id))
    robot = result.scalar_one_or_none()
    if not robot:
        raise HTTPException(status_code=404, detail="Robot not found")

    # Get portfolio info
    port_result = await db.execute(select(Portfolio).where(Portfolio.robot_id == robot_id))
    portfolio = port_result.scalar_one_or_none()

    # Get position count
    pos_result = await db.execute(
        select(func.count(Position.id)).where(Position.robot_id == robot_id)
    )
    num_positions = pos_result.scalar() or 0

    # Get today's trade count
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    trades_result = await db.execute(
        select(func.count(Trade.id)).where(
            Trade.robot_id == robot_id, Trade.executed_at >= today_start
        )
    )
    today_trades = trades_result.scalar() or 0

    response = RobotDetailResponse.model_validate(robot)
    response.portfolio_value = portfolio.total_equity if portfolio else None
    response.total_pnl = portfolio.total_realized_pnl if portfolio else None
    response.num_positions = num_positions
    response.today_trades = today_trades
    return response


@router.post("/", response_model=RobotResponse, status_code=201)
async def create_robot(data: RobotCreate, db: AsyncSession = Depends(get_db)):
    """Create a new trading robot."""
    robot = Robot(
        name=data.name,
        type=RobotType(data.type),
        strategy_id=data.strategy_id,
        config=data.config,
        initial_capital=data.initial_capital,
        current_capital=data.initial_capital,
        max_daily_trades=data.max_daily_trades,
        max_position_value=data.max_position_value,
        is_intraday=data.is_intraday,
        intraday_interval_seconds=data.intraday_interval_seconds,
        auto_update_enabled=data.auto_update_enabled,
        update_frequency_hours=data.update_frequency_hours,
        min_win_rate=data.min_win_rate,
        top_n_strategies=data.top_n_strategies,
    )
    db.add(robot)
    await db.flush()

    # Create portfolio
    portfolio = Portfolio(
        robot_id=robot.id,
        initial_capital=data.initial_capital,
        cash=data.initial_capital,
        total_equity=data.initial_capital,
        peak_equity=data.initial_capital,
    )
    db.add(portfolio)

    # Add mixed strategy weights
    if data.mixed_weights and data.type == "mixed":
        for mw in data.mixed_weights:
            weight = MixedStrategyWeight(
                robot_id=robot.id,
                strategy_id=mw.strategy_id,
                weight=mw.weight,
            )
            db.add(weight)

    await db.flush()
    return robot


@router.put("/{robot_id}", response_model=RobotResponse)
async def update_robot(
    robot_id: int, data: RobotUpdate, db: AsyncSession = Depends(get_db)
):
    """Update a robot's configuration."""
    result = await db.execute(select(Robot).where(Robot.id == robot_id))
    robot = result.scalar_one_or_none()
    if not robot:
        raise HTTPException(status_code=404, detail="Robot not found")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(robot, key, value)

    await db.flush()
    return robot


@router.post("/{robot_id}/start")
async def start_robot(robot_id: int, db: AsyncSession = Depends(get_db)):
    """Start a robot."""
    result = await db.execute(select(Robot).where(Robot.id == robot_id))
    robot = result.scalar_one_or_none()
    if not robot:
        raise HTTPException(status_code=404, detail="Robot not found")

    robot_instance = RobotFactory.create(robot, db)
    await robot_instance.start()

    if robot.is_intraday:
        scheduler_service.add_intraday_job(robot.id, robot.intraday_interval_seconds)

    await db.flush()
    return {"message": f"Robot '{robot.name}' started", "state": robot.state.value}


@router.post("/{robot_id}/stop")
async def stop_robot(robot_id: int, db: AsyncSession = Depends(get_db)):
    """Stop a robot."""
    result = await db.execute(select(Robot).where(Robot.id == robot_id))
    robot = result.scalar_one_or_none()
    if not robot:
        raise HTTPException(status_code=404, detail="Robot not found")

    robot_instance = RobotFactory.create(robot, db)
    await robot_instance.stop()
    scheduler_service.remove_robot_job(robot.id)

    await db.flush()
    return {"message": f"Robot '{robot.name}' stopped", "state": robot.state.value}


@router.post("/{robot_id}/pause")
async def pause_robot(robot_id: int, db: AsyncSession = Depends(get_db)):
    """Pause a robot."""
    result = await db.execute(select(Robot).where(Robot.id == robot_id))
    robot = result.scalar_one_or_none()
    if not robot:
        raise HTTPException(status_code=404, detail="Robot not found")

    robot_instance = RobotFactory.create(robot, db)
    await robot_instance.pause()
    await db.flush()
    return {"message": f"Robot '{robot.name}' paused"}


@router.get("/{robot_id}/positions", response_model=List[PositionResponse])
async def get_robot_positions(robot_id: int, db: AsyncSession = Depends(get_db)):
    """Get all open positions for a robot."""
    result = await db.execute(
        select(Position).where(Position.robot_id == robot_id).order_by(Position.opened_at.desc())
    )
    return result.scalars().all()


@router.get("/{robot_id}/portfolio", response_model=PortfolioResponse)
async def get_robot_portfolio(robot_id: int, db: AsyncSession = Depends(get_db)):
    """Get portfolio summary for a robot."""
    result = await db.execute(select(Portfolio).where(Portfolio.robot_id == robot_id))
    portfolio = result.scalar_one_or_none()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return portfolio


@router.delete("/{robot_id}")
async def delete_robot(robot_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a robot (soft delete by deactivation)."""
    result = await db.execute(select(Robot).where(Robot.id == robot_id))
    robot = result.scalar_one_or_none()
    if not robot:
        raise HTTPException(status_code=404, detail="Robot not found")

    robot.is_active = False
    robot.state = RobotState.STOPPED
    scheduler_service.remove_robot_job(robot.id)
    await db.flush()
    return {"message": f"Robot '{robot.name}' deactivated"}
