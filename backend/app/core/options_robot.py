"""Options trading robot."""

from typing import List
from app.core.robot_base import BaseRobot
from app.models.trade import Trade
from app.schemas.strategy import TradingSignal


class OptionsRobot(BaseRobot):
    """Robot specifically for options trading.
    
    Handles call and put options, including:
    - Buy to open / Sell to close
    - Sell to open / Buy to close (writing)
    - Greeks tracking (delta, gamma, theta, vega)
    """

    async def process(self, signals: List[TradingSignal] = None) -> List[Trade]:
        """Process options trading signals."""
        if not signals:
            return []

        # Filter to only option signals
        option_signals = [
            s for s in signals if s.instrument_type in ("call", "put")
        ]

        if not option_signals:
            self.logger.info("No options signals to process")
            return []

        # Validate options-specific fields
        valid_signals = []
        for signal in option_signals:
            if not signal.strike_price:
                self.logger.warning(f"Missing strike_price for {signal.symbol}, skipping")
                continue
            if not signal.expiry_date:
                self.logger.warning(f"Missing expiry_date for {signal.symbol}, skipping")
                continue
            valid_signals.append(signal)

        self.logger.info(f"Processing {len(valid_signals)} options signals")
        return await self.execute_signals(valid_signals)
