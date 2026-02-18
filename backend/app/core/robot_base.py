"""Base robot class - all robots inherit from this."""

import abc
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.robot import Robot, RobotState, RobotStatus
from app.models.trade import Trade, TradeStatus, TradeAction, InstrumentType, OrderType, Position
from app.models.portfolio import Portfolio, PortfolioSnapshot
from app.models.strategy import Strategy, StrategyPerformance
from app.schemas.strategy import TradingSignal
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger("robot.base")


class BaseRobot(abc.ABC):
    """Abstract base class for all trading robots."""

    def __init__(self, robot: Robot, db: AsyncSession):
        self.robot = robot
        self.db = db
        self.robot_id = robot.id
        self.name = robot.name
        self.logger = get_logger(f"robot.{robot.name}")

    async def initialize(self):
        """Initialize the robot, create portfolio if needed."""
        portfolio = await self._get_portfolio()
        if not portfolio:
            portfolio = Portfolio(
                robot_id=self.robot_id,
                initial_capital=self.robot.initial_capital,
                cash=self.robot.initial_capital,
                total_equity=self.robot.initial_capital,
                peak_equity=self.robot.initial_capital,
            )
            self.db.add(portfolio)
            await self.db.flush()
        self.logger.info(f"Robot '{self.name}' initialized with capital: {portfolio.cash:.2f}")

    async def execute_signals(self, signals: List[TradingSignal]) -> List[Trade]:
        """Execute a batch of trading signals."""
        executed_trades = []
        for signal in signals:
            try:
                trade = await self.execute_signal(signal)
                if trade:
                    executed_trades.append(trade)
            except Exception as e:
                self.logger.error(f"Failed to execute signal for {signal.symbol}: {e}")
                await self._log_status(RobotState.ERROR, f"Signal execution failed: {e}")
        return executed_trades

    async def execute_signal(self, signal: TradingSignal) -> Optional[Trade]:
        """Execute a single trading signal."""
        self.logger.info(
            f"Executing signal: {signal.action} {signal.quantity} {signal.symbol} "
            f"({signal.instrument_type})"
        )

        # Validate the signal
        if not await self._validate_signal(signal):
            self.logger.warning(f"Signal validation failed for {signal.symbol}")
            return None

        # Get current market price (simulated)
        current_price = await self._get_execution_price(signal)
        if current_price is None:
            self.logger.error(f"Cannot get price for {signal.symbol}")
            return None

        # Calculate costs
        commission = abs(current_price * signal.quantity * settings.COMMISSION_RATE)
        slippage = abs(current_price * signal.quantity * settings.SLIPPAGE_RATE)
        total_cost = current_price * signal.quantity + commission + slippage

        # Check if we have enough capital for buys
        if signal.action in ("buy", "buy_to_open"):
            portfolio = await self._get_portfolio()
            if portfolio.cash < total_cost:
                self.logger.warning(
                    f"Insufficient capital: need {total_cost:.2f}, have {portfolio.cash:.2f}"
                )
                return None

        # Create trade record
        trade = Trade(
            robot_id=self.robot_id,
            strategy_id=signal.strategy_id,
            symbol=signal.symbol,
            action=TradeAction(signal.action),
            instrument_type=InstrumentType(signal.instrument_type),
            order_type=OrderType(signal.order_type),
            quantity=signal.quantity,
            price=current_price,
            limit_price=signal.limit_price,
            stop_price=signal.stop_price,
            strike_price=signal.strike_price,
            expiry_date=datetime.strptime(signal.expiry_date, "%Y-%m-%d").date()
            if signal.expiry_date else None,
            status=TradeStatus.EXECUTED,
            commission=commission,
            slippage=slippage,
            total_cost=total_cost,
            stop_loss=signal.stop_loss,
            take_profit=signal.take_profit,
            signal_source=signal.signal_source,
            notes=signal.notes,
            signal_time=signal.timestamp,
            submitted_at=datetime.utcnow(),
            executed_at=datetime.utcnow(),
        )

        self.db.add(trade)
        await self.db.flush()

        # Update position and portfolio
        await self._update_position(signal, current_price, trade)
        await self._update_portfolio(signal, current_price, commission, slippage, trade)

        # Update robot state
        self.robot.last_trade_at = datetime.utcnow()
        self.robot.last_heartbeat = datetime.utcnow()

        self.logger.info(
            f"Trade executed: {signal.action} {signal.quantity} {signal.symbol} "
            f"@ {current_price:.2f}, cost: {total_cost:.2f}"
        )

        return trade

    async def _validate_signal(self, signal: TradingSignal) -> bool:
        """Validate a trading signal before execution."""
        # Check daily trade limit
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        result = await self.db.execute(
            select(func.count(Trade.id)).where(
                Trade.robot_id == self.robot_id,
                Trade.executed_at >= today_start,
            )
        )
        today_trades = result.scalar() or 0
        if today_trades >= self.robot.max_daily_trades:
            self.logger.warning(f"Daily trade limit reached: {today_trades}")
            return False

        # Check position value limit
        if signal.action in ("buy", "buy_to_open"):
            estimated_value = signal.quantity * (signal.limit_price or 100)  # rough estimate
            if estimated_value > self.robot.max_position_value:
                self.logger.warning(f"Position value exceeds limit: {estimated_value}")
                return False

        return True

    async def _get_execution_price(self, signal: TradingSignal) -> Optional[float]:
        """Get execution price - uses limit price or market data."""
        if signal.order_type == "limit" and signal.limit_price:
            return signal.limit_price

        # Get market price from data service
        from app.services.market_data import market_data_service
        price = await market_data_service.get_current_price(
            signal.symbol, signal.instrument_type,
            signal.strike_price, signal.expiry_date
        )
        return price

    async def _update_position(self, signal: TradingSignal, price: float, trade: Trade):
        """Update or create position based on trade."""
        # Find existing position
        result = await self.db.execute(
            select(Position).where(
                Position.robot_id == self.robot_id,
                Position.symbol == signal.symbol,
                Position.instrument_type == InstrumentType(signal.instrument_type),
            )
        )
        position = result.scalar_one_or_none()

        is_buy = signal.action in ("buy", "buy_to_open")
        is_sell = signal.action in ("sell", "sell_to_close", "sell_to_open", "buy_to_close")

        if position:
            if is_buy:
                # Average up/down
                total_cost = position.cost_basis + (price * signal.quantity)
                total_qty = position.quantity + signal.quantity
                position.avg_entry_price = total_cost / total_qty if total_qty > 0 else 0
                position.quantity = total_qty
                position.cost_basis = total_cost
            elif is_sell:
                # Reduce position
                realized_pnl = (price - position.avg_entry_price) * signal.quantity
                position.quantity -= signal.quantity
                position.realized_pnl += realized_pnl
                trade.realized_pnl = realized_pnl
                trade.pnl_percentage = (
                    (realized_pnl / (position.avg_entry_price * signal.quantity)) * 100
                    if position.avg_entry_price > 0 else 0
                )
                position.cost_basis = position.avg_entry_price * position.quantity

                # Close position if quantity is 0
                if position.quantity <= 0:
                    await self.db.delete(position)
                    trade.closed_at = datetime.utcnow()
        else:
            if is_buy:
                position = Position(
                    robot_id=self.robot_id,
                    symbol=signal.symbol,
                    instrument_type=InstrumentType(signal.instrument_type),
                    quantity=signal.quantity,
                    avg_entry_price=price,
                    current_price=price,
                    market_value=price * signal.quantity,
                    cost_basis=price * signal.quantity,
                    strike_price=signal.strike_price,
                    expiry_date=datetime.strptime(signal.expiry_date, "%Y-%m-%d").date()
                    if signal.expiry_date else None,
                    stop_loss=signal.stop_loss,
                    take_profit=signal.take_profit,
                )
                self.db.add(position)
            elif is_sell:
                # Short selling - create negative position
                position = Position(
                    robot_id=self.robot_id,
                    symbol=signal.symbol,
                    instrument_type=InstrumentType(signal.instrument_type),
                    quantity=-signal.quantity,
                    avg_entry_price=price,
                    current_price=price,
                    market_value=-price * signal.quantity,
                    cost_basis=-price * signal.quantity,
                )
                self.db.add(position)

        if position and position.quantity > 0:
            position.current_price = price
            position.market_value = position.quantity * price
            position.unrealized_pnl = (price - position.avg_entry_price) * position.quantity
            position.unrealized_pnl_pct = (
                (position.unrealized_pnl / position.cost_basis) * 100
                if position.cost_basis != 0 else 0
            )

        await self.db.flush()

    async def _update_portfolio(
        self, signal: TradingSignal, price: float,
        commission: float, slippage: float, trade: Trade
    ):
        """Update portfolio after a trade."""
        portfolio = await self._get_portfolio()
        is_buy = signal.action in ("buy", "buy_to_open")

        if is_buy:
            portfolio.cash -= (price * signal.quantity + commission + slippage)
        else:
            portfolio.cash += (price * signal.quantity - commission - slippage)
            portfolio.total_realized_pnl += trade.realized_pnl

        portfolio.total_commission += commission
        portfolio.total_trades += 1

        if trade.realized_pnl > 0:
            portfolio.winning_trades += 1
        elif trade.realized_pnl < 0:
            portfolio.losing_trades += 1

        # Recalculate total equity
        positions_value = await self._calculate_positions_value()
        portfolio.total_market_value = positions_value
        portfolio.total_equity = portfolio.cash + positions_value
        portfolio.total_unrealized_pnl = positions_value - await self._calculate_positions_cost()

        # Update drawdown
        if portfolio.total_equity > portfolio.peak_equity:
            portfolio.peak_equity = portfolio.total_equity
        drawdown = (portfolio.peak_equity - portfolio.total_equity) / portfolio.peak_equity
        if drawdown > portfolio.max_drawdown:
            portfolio.max_drawdown = drawdown

        portfolio.total_return_pct = (
            (portfolio.total_equity - portfolio.initial_capital) / portfolio.initial_capital * 100
        )

        # Update robot capital
        self.robot.current_capital = portfolio.total_equity

        await self.db.flush()

    async def _get_portfolio(self) -> Portfolio:
        """Get the robot's portfolio."""
        result = await self.db.execute(
            select(Portfolio).where(Portfolio.robot_id == self.robot_id)
        )
        return result.scalar_one_or_none()

    async def _calculate_positions_value(self) -> float:
        """Calculate total market value of all positions."""
        result = await self.db.execute(
            select(func.coalesce(func.sum(Position.market_value), 0.0)).where(
                Position.robot_id == self.robot_id
            )
        )
        return result.scalar() or 0.0

    async def _calculate_positions_cost(self) -> float:
        """Calculate total cost basis of all positions."""
        result = await self.db.execute(
            select(func.coalesce(func.sum(Position.cost_basis), 0.0)).where(
                Position.robot_id == self.robot_id
            )
        )
        return result.scalar() or 0.0

    async def _log_status(self, state: RobotState, message: str, error: str = None):
        """Log robot status."""
        status = RobotStatus(
            robot_id=self.robot_id,
            state=state,
            message=message,
            error_detail=error,
        )
        self.db.add(status)
        self.robot.state = state
        self.robot.last_heartbeat = datetime.utcnow()
        await self.db.flush()

    async def take_portfolio_snapshot(self):
        """Take a snapshot of the current portfolio state for charting."""
        portfolio = await self._get_portfolio()
        if not portfolio:
            return

        # Count positions
        pos_result = await self.db.execute(
            select(func.count(Position.id)).where(Position.robot_id == self.robot_id)
        )
        num_positions = pos_result.scalar() or 0

        # Count today's trades
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        trades_result = await self.db.execute(
            select(func.count(Trade.id)).where(
                Trade.robot_id == self.robot_id,
                Trade.executed_at >= today_start,
            )
        )
        today_trades = trades_result.scalar() or 0

        snapshot = PortfolioSnapshot(
            portfolio_id=portfolio.id,
            total_equity=portfolio.total_equity,
            cash=portfolio.cash,
            market_value=portfolio.total_market_value,
            daily_pnl=portfolio.daily_pnl,
            daily_return_pct=(portfolio.daily_pnl / portfolio.initial_capital * 100)
            if portfolio.initial_capital > 0 else 0,
            cumulative_return_pct=portfolio.total_return_pct,
            drawdown_pct=portfolio.max_drawdown * 100,
            num_positions=num_positions,
            num_trades_today=today_trades,
        )
        self.db.add(snapshot)
        await self.db.flush()

    @abc.abstractmethod
    async def process(self, signals: List[TradingSignal] = None) -> List[Trade]:
        """Process signals - implemented by subclasses."""
        pass

    async def start(self):
        """Start the robot."""
        await self.initialize()
        await self._log_status(RobotState.RUNNING, "Robot started")
        self.logger.info(f"Robot '{self.name}' started")

    async def stop(self):
        """Stop the robot."""
        await self._log_status(RobotState.STOPPED, "Robot stopped")
        self.logger.info(f"Robot '{self.name}' stopped")

    async def pause(self):
        """Pause the robot."""
        await self._log_status(RobotState.PAUSED, "Robot paused")

    async def resume(self):
        """Resume the robot."""
        await self._log_status(RobotState.RUNNING, "Robot resumed")
