"""Monitoring service - tracks robot health, strategy performance, and alerts."""

from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.strategy import Strategy, StrategyPerformance
from app.models.robot import Robot, RobotState
from app.models.trade import Trade, TradeStatus
from app.models.portfolio import Portfolio
from app.utils.logger import get_logger

logger = get_logger("monitoring")


class MonitoringService:
    """Service to monitor robot health and update performance metrics."""

    async def update_strategy_performance(self, db: AsyncSession, strategy_id: int):
        """Update performance metrics for a single strategy."""
        result = await db.execute(
            select(Trade).where(
                Trade.strategy_id == strategy_id,
                Trade.status == TradeStatus.EXECUTED,
            )
        )
        trades = result.scalars().all()

        if not trades:
            return

        pnls = [t.realized_pnl for t in trades if t.realized_pnl != 0]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]

        # Get or create performance record
        perf_result = await db.execute(
            select(StrategyPerformance).where(
                StrategyPerformance.strategy_id == strategy_id
            )
        )
        perf = perf_result.scalar_one_or_none()
        if not perf:
            perf = StrategyPerformance(strategy_id=strategy_id)
            db.add(perf)

        perf.total_trades = len(trades)
        perf.winning_trades = len(wins)
        perf.losing_trades = len(losses)
        perf.win_rate = len(wins) / len(pnls) if pnls else 0
        perf.total_pnl = sum(pnls)
        perf.avg_pnl_per_trade = sum(pnls) / len(pnls) if pnls else 0
        perf.avg_win = sum(wins) / len(wins) if wins else 0
        perf.avg_loss = sum(losses) / len(losses) if losses else 0
        perf.profit_factor = abs(sum(wins) / sum(losses)) if losses and sum(losses) != 0 else 0

        # Calculate max drawdown
        cumulative_pnl = 0
        peak = 0
        max_dd = 0
        for p in pnls:
            cumulative_pnl += p
            peak = max(peak, cumulative_pnl)
            dd = peak - cumulative_pnl
            max_dd = max(max_dd, dd)
        perf.max_drawdown = max_dd

        # Calculate Sharpe ratio (simplified)
        if len(pnls) > 1:
            import numpy as np
            returns = np.array(pnls)
            if returns.std() > 0:
                perf.sharpe_ratio = float(returns.mean() / returns.std() * (252 ** 0.5))

        # Consecutive wins/losses
        max_consec_wins = 0
        max_consec_losses = 0
        current_wins = 0
        current_losses = 0
        for p in pnls:
            if p > 0:
                current_wins += 1
                current_losses = 0
                max_consec_wins = max(max_consec_wins, current_wins)
            elif p < 0:
                current_losses += 1
                current_wins = 0
                max_consec_losses = max(max_consec_losses, current_losses)
        perf.max_consecutive_wins = max_consec_wins
        perf.max_consecutive_losses = max_consec_losses

        perf.updated_at = datetime.utcnow()
        await db.flush()

    async def update_all_strategy_performance(self, db: AsyncSession):
        """Update performance for all active strategies."""
        result = await db.execute(select(Strategy.id))
        strategy_ids = [row[0] for row in result.all()]

        for sid in strategy_ids:
            try:
                await self.update_strategy_performance(db, sid)
            except Exception as e:
                logger.error(f"Error updating performance for strategy {sid}: {e}")

    async def get_system_status(self, db: AsyncSession) -> dict:
        """Get overall system status."""
        # Count robots
        robots_result = await db.execute(select(func.count(Robot.id)))
        total_robots = robots_result.scalar() or 0

        active_result = await db.execute(
            select(func.count(Robot.id)).where(Robot.is_active == True)
        )
        active_robots = active_result.scalar() or 0

        running_result = await db.execute(
            select(func.count(Robot.id)).where(Robot.state == RobotState.RUNNING)
        )
        running_robots = running_result.scalar() or 0

        error_result = await db.execute(
            select(func.count(Robot.id)).where(Robot.state == RobotState.ERROR)
        )
        error_robots = error_result.scalar() or 0

        # Today's trades
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        trades_result = await db.execute(
            select(func.count(Trade.id)).where(Trade.executed_at >= today_start)
        )
        today_trades = trades_result.scalar() or 0

        # Total portfolio value
        portfolio_result = await db.execute(
            select(func.sum(Portfolio.total_equity))
        )
        total_equity = portfolio_result.scalar() or 0

        return {
            "total_robots": total_robots,
            "active_robots": active_robots,
            "running_robots": running_robots,
            "error_robots": error_robots,
            "today_trades": today_trades,
            "total_equity": total_equity,
            "system_time": datetime.utcnow().isoformat(),
            "status": "healthy" if error_robots == 0 else "degraded",
        }


# Singleton
monitoring_service = MonitoringService()
