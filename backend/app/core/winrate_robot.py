"""Win-rate based strategy selection robot."""

from typing import List
from sqlalchemy import select

from app.core.robot_base import BaseRobot
from app.models.trade import Trade
from app.models.strategy import Strategy, StrategyPerformance, StrategyStatus
from app.schemas.strategy import TradingSignal


class WinRateRobot(BaseRobot):
    """Robot that selects strategies based on their historical win rate.
    
    Only executes signals from top-performing strategies, ranked by win rate.
    Dynamically adjusts which strategies to follow based on performance.
    """

    async def process(self, signals: List[TradingSignal] = None) -> List[Trade]:
        """Process signals - only from top win-rate strategies."""
        if not signals:
            return []

        # Get top strategies by win rate
        top_strategies = await self._get_top_strategies()
        if not top_strategies:
            self.logger.warning("No strategies meet minimum win rate criteria")
            return []

        top_strategy_ids = {s.id for s in top_strategies}
        top_strategy_names = {s.name for s in top_strategies}

        # Filter signals to only those from top strategies
        filtered_signals = [
            s for s in signals
            if s.strategy_id in top_strategy_ids or s.strategy_name in top_strategy_names
        ]

        if not filtered_signals:
            self.logger.info("No signals from top-performing strategies")
            return []

        self.logger.info(
            f"Processing {len(filtered_signals)} signals from "
            f"{len(top_strategies)} top strategies "
            f"(min win rate: {self.robot.min_win_rate:.1%})"
        )

        # Weight signals by strategy win rate
        strategy_win_rates = {s.id: s.performance.win_rate for s in top_strategies if s.performance}
        adjusted_signals = []
        for signal in filtered_signals:
            win_rate = strategy_win_rates.get(signal.strategy_id, self.robot.min_win_rate)
            adjusted = signal.model_copy()
            # Scale quantity by win rate confidence
            confidence = min(win_rate / 0.7, 1.5)  # Cap at 1.5x for very high win rates
            adjusted.quantity = max(1, int(signal.quantity * confidence))
            adjusted_signals.append(adjusted)

        return await self.execute_signals(adjusted_signals)

    async def _get_top_strategies(self) -> List[Strategy]:
        """Get top N strategies by win rate."""
        result = await self.db.execute(
            select(Strategy)
            .join(StrategyPerformance, Strategy.id == StrategyPerformance.strategy_id)
            .where(
                Strategy.status == StrategyStatus.ACTIVE,
                StrategyPerformance.win_rate >= self.robot.min_win_rate,
                StrategyPerformance.total_trades >= 10,  # Minimum trades for significance
            )
            .order_by(StrategyPerformance.win_rate.desc())
            .limit(self.robot.top_n_strategies)
        )
        strategies = result.scalars().all()

        if strategies:
            self.logger.info(
                f"Top strategies: {', '.join(s.name for s in strategies)} "
                f"(win rates: {', '.join(f'{s.performance.win_rate:.1%}' for s in strategies if s.performance)})"
            )

        return strategies
