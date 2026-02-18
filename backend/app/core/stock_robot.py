"""Stock trading robot."""

from typing import List, Optional
from app.core.robot_base import BaseRobot
from app.models.trade import Trade
from app.schemas.strategy import TradingSignal


class StockRobot(BaseRobot):
    """Robot specifically for stock trading.
    
    Receives signals externally and executes stock trades.
    Filters to only process stock-type signals.
    """

    async def process(self, signals: List[TradingSignal] = None) -> List[Trade]:
        """Process stock trading signals."""
        if not signals:
            return []

        # Filter to only stock signals
        stock_signals = [
            s for s in signals if s.instrument_type == "stock"
        ]

        if not stock_signals:
            self.logger.info("No stock signals to process")
            return []

        self.logger.info(f"Processing {len(stock_signals)} stock signals")
        return await self.execute_signals(stock_signals)
