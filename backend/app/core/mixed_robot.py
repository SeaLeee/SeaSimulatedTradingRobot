"""Mixed strategy robot - executes multiple strategies with weighted allocation."""

from typing import List
from sqlalchemy import select

from app.core.robot_base import BaseRobot
from app.models.trade import Trade
from app.models.strategy import MixedStrategyWeight, Strategy
from app.schemas.strategy import TradingSignal


class MixedRobot(BaseRobot):
    """Robot that executes multiple strategies with weighted capital allocation.
    
    Each strategy is assigned a weight (0-1), and the robot allocates capital
    proportionally when executing signals from different strategies.
    """

    async def process(self, signals: List[TradingSignal] = None) -> List[Trade]:
        """Process signals from multiple strategies with weight-based allocation."""
        if not signals:
            return []

        # Load strategy weights
        weights = await self._load_weights()
        if not weights:
            self.logger.warning("No mixed strategy weights configured")
            return await self.execute_signals(signals)

        # Group signals by strategy
        strategy_signals = {}
        for signal in signals:
            sid = signal.strategy_id or signal.strategy_name
            if sid not in strategy_signals:
                strategy_signals[sid] = []
            strategy_signals[sid].append(signal)

        # Execute signals with weighted quantity adjustment
        all_trades = []
        for strategy_key, strat_signals in strategy_signals.items():
            weight = weights.get(strategy_key, 1.0 / len(strategy_signals))
            self.logger.info(
                f"Processing {len(strat_signals)} signals from strategy "
                f"'{strategy_key}' with weight {weight:.2f}"
            )

            # Adjust quantity based on weight
            adjusted_signals = []
            for signal in strat_signals:
                adjusted = signal.model_copy()
                adjusted.quantity = max(1, int(signal.quantity * weight))
                adjusted_signals.append(adjusted)

            trades = await self.execute_signals(adjusted_signals)
            all_trades.extend(trades)

        return all_trades

    async def _load_weights(self) -> dict:
        """Load strategy weights for this robot."""
        result = await self.db.execute(
            select(MixedStrategyWeight, Strategy).join(
                Strategy, MixedStrategyWeight.strategy_id == Strategy.id
            ).where(MixedStrategyWeight.robot_id == self.robot_id)
        )
        rows = result.all()

        weights = {}
        total_weight = sum(row[0].weight for row in rows)
        for msw, strategy in rows:
            normalized_weight = msw.weight / total_weight if total_weight > 0 else 1.0
            weights[strategy.id] = normalized_weight
            weights[strategy.name] = normalized_weight

        return weights
