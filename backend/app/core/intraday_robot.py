"""Intraday trading robot - optimized for fast execution during market hours."""

from typing import List
from datetime import datetime

from app.core.robot_base import BaseRobot
from app.models.trade import Trade
from app.models.robot import RobotState
from app.schemas.strategy import TradingSignal
from app.config import settings


class IntradayRobot(BaseRobot):
    """Robot optimized for intraday trading, especially options day trading.
    
    Features:
    - Fast signal processing with minimal latency
    - Automatic position closing before market close
    - Configurable check intervals (default 60s)
    - Supports both stock and options intraday
    - Enforces day-trading rules (no overnight positions)
    """

    async def process(self, signals: List[TradingSignal] = None) -> List[Trade]:
        """Process intraday signals with urgency."""
        # Check if market is open
        if not self._is_market_hours():
            self.logger.info("Market is closed, skipping intraday processing")
            return []

        # Check if near market close - close all positions
        if self._near_market_close(minutes=15):
            self.logger.info("Near market close, closing all positions")
            close_trades = await self._close_all_positions()
            return close_trades

        if not signals:
            return []

        # Prioritize signals by urgency
        prioritized = self._prioritize_signals(signals)
        self.logger.info(f"Processing {len(prioritized)} intraday signals")

        return await self.execute_signals(prioritized)

    def _is_market_hours(self) -> bool:
        """Check if current time is within market hours."""
        now = datetime.utcnow()
        # Convert to Eastern time (simplified - in production use pytz)
        # UTC-5 for EST, UTC-4 for EDT
        eastern_hour = now.hour - 5  # Simplified EST

        market_open = settings.MARKET_OPEN_HOUR + settings.MARKET_OPEN_MINUTE / 60
        market_close = settings.MARKET_CLOSE_HOUR + settings.MARKET_CLOSE_MINUTE / 60
        current = eastern_hour + now.minute / 60

        return market_open <= current <= market_close

    def _near_market_close(self, minutes: int = 15) -> bool:
        """Check if we're within N minutes of market close."""
        now = datetime.utcnow()
        eastern_hour = now.hour - 5
        current_minutes = eastern_hour * 60 + now.minute
        close_minutes = settings.MARKET_CLOSE_HOUR * 60 + settings.MARKET_CLOSE_MINUTE

        return 0 < (close_minutes - current_minutes) <= minutes

    def _prioritize_signals(self, signals: List[TradingSignal]) -> List[TradingSignal]:
        """Prioritize signals for intraday execution.
        
        Priority order:
        1. Close/exit signals (risk management)
        2. Signals with stop-loss triggered
        3. New entry signals
        """
        close_signals = []
        entry_signals = []

        for signal in signals:
            if signal.action in ("sell", "sell_to_close", "buy_to_close"):
                close_signals.append(signal)
            else:
                entry_signals.append(signal)

        return close_signals + entry_signals

    async def _close_all_positions(self) -> List[Trade]:
        """Close all open positions before market close."""
        from sqlalchemy import select
        from app.models.trade import Position

        result = await self.db.execute(
            select(Position).where(
                Position.robot_id == self.robot_id,
                Position.quantity > 0,
            )
        )
        positions = result.scalars().all()

        close_signals = []
        for pos in positions:
            action = "sell" if pos.instrument_type.value == "stock" else "sell_to_close"
            signal = TradingSignal(
                symbol=pos.symbol,
                action=action,
                instrument_type=pos.instrument_type.value,
                quantity=abs(pos.quantity),
                order_type="market",
                strike_price=pos.strike_price,
                expiry_date=pos.expiry_date.isoformat() if pos.expiry_date else None,
                signal_source="intraday_auto_close",
                notes="Auto-close before market close",
            )
            close_signals.append(signal)

        if close_signals:
            self.logger.info(f"Auto-closing {len(close_signals)} positions")
            return await self.execute_signals(close_signals)

        return []
