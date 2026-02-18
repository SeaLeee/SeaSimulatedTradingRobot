"""n8n Webhook endpoints - for integration with n8n automation system."""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.robot import Robot
from app.models.strategy import Strategy, StrategyType, StrategyStatus
from app.schemas.strategy import TradingSignal, BatchSignals, StrategyCreate
from app.core.robot_factory import RobotFactory
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger("webhook")
router = APIRouter()


async def verify_webhook_secret(x_webhook_secret: Optional[str] = Header(None)):
    """Verify n8n webhook secret."""
    if settings.N8N_WEBHOOK_SECRET and x_webhook_secret != settings.N8N_WEBHOOK_SECRET:
        raise HTTPException(status_code=403, detail="Invalid webhook secret")


@router.post("/n8n/signals")
async def n8n_receive_signals(
    data: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
    _: None = Depends(verify_webhook_secret),
):
    """Receive trading signals from n8n.
    
    Expected n8n payload format:
    {
        "robot_id": 1,  // or "robot_name": "my_robot"
        "signals": [
            {
                "symbol": "AAPL",
                "action": "buy",
                "instrument_type": "stock",
                "quantity": 100,
                "order_type": "market",
                "stop_loss": 145.0,
                "take_profit": 165.0
            }
        ]
    }
    """
    logger.info(f"Received n8n webhook: {len(data.get('signals', []))} signals")

    # Resolve robot
    robot_id = data.get("robot_id")
    robot_name = data.get("robot_name")

    if robot_id:
        result = await db.execute(select(Robot).where(Robot.id == robot_id))
    elif robot_name:
        result = await db.execute(select(Robot).where(Robot.name == robot_name))
    else:
        raise HTTPException(status_code=400, detail="robot_id or robot_name is required")

    robot = result.scalar_one_or_none()
    if not robot:
        raise HTTPException(status_code=404, detail="Robot not found")

    if not robot.is_active:
        raise HTTPException(status_code=400, detail="Robot is not active")

    # Parse signals
    signals = []
    for sig_data in data.get("signals", []):
        try:
            signal = TradingSignal(
                signal_source="n8n",
                **sig_data,
            )
            signals.append(signal)
        except Exception as e:
            logger.error(f"Invalid signal data: {sig_data}, error: {e}")

    if not signals:
        return {"status": "no_valid_signals", "processed": 0}

    # Execute
    robot_instance = RobotFactory.create(robot, db)
    trades = await robot_instance.process(signals)
    await db.flush()

    return {
        "status": "success",
        "processed": len(trades),
        "trade_ids": [t.id for t in trades],
        "robot": robot.name,
    }


@router.post("/n8n/strategy")
async def n8n_create_strategy(
    data: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
    _: None = Depends(verify_webhook_secret),
):
    """Create or update a strategy from n8n.
    
    Expected payload:
    {
        "name": "MACD Crossover",
        "type": "stock",
        "parameters": {...},
        "signals_format": {...}
    }
    """
    logger.info(f"Received n8n strategy update: {data.get('name')}")

    # Check if strategy exists
    name = data.get("name")
    if name:
        result = await db.execute(select(Strategy).where(Strategy.name == name))
        existing = result.scalar_one_or_none()
        if existing:
            # Update existing
            for key in ("parameters", "description", "signals_format"):
                if key in data:
                    setattr(existing, key, data[key])
            existing.version += 1
            existing.source = "n8n"
            await db.flush()
            return {"status": "updated", "strategy_id": existing.id, "version": existing.version}

    # Create new
    strategy = Strategy(
        name=data.get("name", "n8n_strategy"),
        type=StrategyType(data.get("type", "stock")),
        description=data.get("description", "Created from n8n"),
        parameters=data.get("parameters", {}),
        signals_format=data.get("signals_format", {}),
        source="n8n",
    )
    db.add(strategy)
    await db.flush()

    return {"status": "created", "strategy_id": strategy.id}


@router.post("/n8n/control")
async def n8n_robot_control(
    data: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
    _: None = Depends(verify_webhook_secret),
):
    """Control robots from n8n.
    
    Expected payload:
    {
        "robot_id": 1,
        "action": "start" | "stop" | "pause" | "resume"
    }
    """
    robot_id = data.get("robot_id")
    action = data.get("action", "").lower()

    if not robot_id or action not in ("start", "stop", "pause", "resume"):
        raise HTTPException(status_code=400, detail="Invalid control command")

    result = await db.execute(select(Robot).where(Robot.id == robot_id))
    robot = result.scalar_one_or_none()
    if not robot:
        raise HTTPException(status_code=404, detail="Robot not found")

    robot_instance = RobotFactory.create(robot, db)

    if action == "start":
        await robot_instance.start()
    elif action == "stop":
        await robot_instance.stop()
    elif action == "pause":
        await robot_instance.pause()
    elif action == "resume":
        await robot_instance.resume()

    await db.flush()
    return {"status": "success", "robot": robot.name, "state": robot.state.value}


@router.get("/n8n/status")
async def n8n_get_status(
    db: AsyncSession = Depends(get_db),
    _: None = Depends(verify_webhook_secret),
):
    """Get system status for n8n monitoring."""
    from app.services.monitoring import monitoring_service
    status = await monitoring_service.get_system_status(db)
    return status
