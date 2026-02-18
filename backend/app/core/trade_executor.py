"""Trade executor - handles the actual execution simulation."""

from datetime import datetime
from typing import Optional
import random

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger("trade_executor")


class TradeExecutor:
    """Simulated trade executor.
    
    Simulates order execution with realistic features:
    - Market/Limit/Stop order handling
    - Commission calculation
    - Slippage simulation
    - Partial fills (optional)
    """

    def __init__(self):
        self.commission_rate = settings.COMMISSION_RATE
        self.slippage_rate = settings.SLIPPAGE_RATE

    def calculate_execution_price(
        self, market_price: float, order_type: str,
        action: str, limit_price: float = None,
        stop_price: float = None
    ) -> Optional[float]:
        """Calculate the simulated execution price."""
        is_buy = action in ("buy", "buy_to_open")

        if order_type == "market":
            # Apply slippage
            slippage = market_price * self.slippage_rate
            if is_buy:
                return market_price + slippage
            else:
                return market_price - slippage

        elif order_type == "limit":
            if limit_price is None:
                return None
            if is_buy and market_price <= limit_price:
                return min(market_price, limit_price)
            elif not is_buy and market_price >= limit_price:
                return max(market_price, limit_price)
            return None  # Limit not reached

        elif order_type == "stop":
            if stop_price is None:
                return None
            if is_buy and market_price >= stop_price:
                return market_price + (market_price * self.slippage_rate)
            elif not is_buy and market_price <= stop_price:
                return market_price - (market_price * self.slippage_rate)
            return None  # Stop not triggered

        elif order_type == "stop_limit":
            if stop_price is None or limit_price is None:
                return None
            # Stop triggered, then limit order
            if is_buy and market_price >= stop_price and market_price <= limit_price:
                return min(market_price, limit_price)
            elif not is_buy and market_price <= stop_price and market_price >= limit_price:
                return max(market_price, limit_price)
            return None

        return market_price

    def calculate_commission(self, price: float, quantity: int) -> float:
        """Calculate trading commission."""
        return abs(price * quantity * self.commission_rate)

    def calculate_slippage(self, price: float, quantity: int) -> float:
        """Calculate simulated slippage."""
        return abs(price * quantity * self.slippage_rate)

    def simulate_partial_fill(self, quantity: int, fill_rate: float = 0.95) -> int:
        """Simulate partial fill - most of the time it's full fill."""
        if random.random() < fill_rate:
            return quantity
        return max(1, int(quantity * random.uniform(0.5, 0.99)))


# Singleton instance
trade_executor = TradeExecutor()
