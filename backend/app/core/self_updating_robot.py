"""Self-updating strategy robot - uses performance feedback and/or LLM to refine strategies."""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy import select, func
import json

from app.core.robot_base import BaseRobot
from app.models.trade import Trade, TradeStatus
from app.models.strategy import Strategy, StrategyPerformance
from app.models.robot import RobotState
from app.schemas.strategy import TradingSignal
from app.config import settings


class SelfUpdatingRobot(BaseRobot):
    """Robot that can update its own strategy parameters based on performance.
    
    Update methods:
    1. Performance-based: Adjusts parameters based on statistical analysis of results
    2. LLM-based: Uses GPT/LLM API to suggest parameter modifications
    3. Bayesian optimization: Uses scipy to optimize strategy parameters
    
    The robot periodically evaluates its strategy and makes adjustments
    to improve performance over time.
    """

    async def process(self, signals: List[TradingSignal] = None) -> List[Trade]:
        """Process signals and check if strategy update is needed."""
        # Check if strategy update is due
        if self.robot.auto_update_enabled:
            await self._maybe_update_strategy()

        if not signals:
            return []

        return await self.execute_signals(signals)

    async def _maybe_update_strategy(self):
        """Check if it's time to update the strategy."""
        if not self.robot.last_strategy_update:
            await self._update_strategy()
            return

        hours_since_update = (
            datetime.utcnow() - self.robot.last_strategy_update
        ).total_seconds() / 3600

        if hours_since_update >= self.robot.update_frequency_hours:
            await self._update_strategy()

    async def _update_strategy(self):
        """Update strategy based on performance analysis."""
        self.logger.info("Starting strategy self-update...")

        try:
            # Get current strategy
            if not self.robot.strategy_id:
                self.logger.warning("No strategy assigned for self-update")
                return

            result = await self.db.execute(
                select(Strategy).where(Strategy.id == self.robot.strategy_id)
            )
            strategy = result.scalar_one_or_none()
            if not strategy:
                return

            # Analyze recent performance
            performance_data = await self._analyze_performance()

            # Choose update method
            update_method = self.robot.config.get("update_method", "performance")

            if update_method == "llm" and settings.OPENAI_API_KEY:
                new_params = await self._llm_update(strategy, performance_data)
            elif update_method == "bayesian":
                new_params = await self._bayesian_update(strategy, performance_data)
            else:
                new_params = await self._performance_update(strategy, performance_data)

            if new_params:
                # Update strategy
                old_params = strategy.parameters.copy() if strategy.parameters else {}
                strategy.parameters = {**old_params, **new_params}
                strategy.version += 1
                strategy.updated_at = datetime.utcnow()

                self.robot.last_strategy_update = datetime.utcnow()

                self.logger.info(
                    f"Strategy '{strategy.name}' updated to v{strategy.version}. "
                    f"Changes: {new_params}"
                )
                await self._log_status(
                    RobotState.RUNNING,
                    f"Strategy updated to v{strategy.version}: {json.dumps(new_params)}"
                )
            else:
                self.robot.last_strategy_update = datetime.utcnow()
                self.logger.info("No strategy updates needed")

            await self.db.flush()

        except Exception as e:
            self.logger.error(f"Strategy update failed: {e}")
            await self._log_status(RobotState.ERROR, f"Strategy update failed: {e}")

    async def _analyze_performance(self) -> Dict[str, Any]:
        """Analyze recent trading performance."""
        # Get recent trades (last 30 days)
        since = datetime.utcnow() - timedelta(days=30)
        result = await self.db.execute(
            select(Trade).where(
                Trade.robot_id == self.robot_id,
                Trade.status == TradeStatus.EXECUTED,
                Trade.executed_at >= since,
            ).order_by(Trade.executed_at.desc())
        )
        trades = result.scalars().all()

        if not trades:
            return {"total_trades": 0, "recommendation": "insufficient_data"}

        # Calculate metrics
        pnls = [t.realized_pnl for t in trades if t.realized_pnl != 0]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]

        analysis = {
            "total_trades": len(trades),
            "trades_with_pnl": len(pnls),
            "winning_trades": len(wins),
            "losing_trades": len(losses),
            "win_rate": len(wins) / len(pnls) if pnls else 0,
            "avg_win": sum(wins) / len(wins) if wins else 0,
            "avg_loss": sum(losses) / len(losses) if losses else 0,
            "total_pnl": sum(pnls),
            "profit_factor": abs(sum(wins) / sum(losses)) if losses and sum(losses) != 0 else float('inf'),
            "symbols_traded": list(set(t.symbol for t in trades)),
            "avg_trade_size": sum(t.quantity for t in trades) / len(trades),
        }

        # Determine recommendation
        if analysis["win_rate"] < 0.4:
            analysis["recommendation"] = "reduce_position_size"
        elif analysis["win_rate"] > 0.6 and analysis["profit_factor"] > 1.5:
            analysis["recommendation"] = "increase_position_size"
        elif analysis["avg_loss"] and abs(analysis["avg_loss"]) > analysis["avg_win"] * 2:
            analysis["recommendation"] = "tighten_stop_loss"
        else:
            analysis["recommendation"] = "maintain"

        return analysis

    async def _performance_update(
        self, strategy: Strategy, performance: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Update strategy based on performance statistics."""
        if performance.get("total_trades", 0) < 10:
            return None

        recommendation = performance.get("recommendation", "maintain")
        current_params = strategy.parameters or {}
        updates = {}

        if recommendation == "reduce_position_size":
            current_risk = current_params.get("risk_per_trade", 0.02)
            updates["risk_per_trade"] = max(0.005, current_risk * 0.8)
            current_max = current_params.get("max_position_size", 10000)
            updates["max_position_size"] = max(1000, current_max * 0.8)

        elif recommendation == "increase_position_size":
            current_risk = current_params.get("risk_per_trade", 0.02)
            updates["risk_per_trade"] = min(0.05, current_risk * 1.2)
            current_max = current_params.get("max_position_size", 10000)
            updates["max_position_size"] = min(50000, current_max * 1.2)

        elif recommendation == "tighten_stop_loss":
            current_sl = current_params.get("stop_loss_pct", 0.05)
            updates["stop_loss_pct"] = max(0.01, current_sl * 0.8)

        updates["last_auto_update"] = datetime.utcnow().isoformat()
        updates["update_reason"] = recommendation

        return updates if len(updates) > 2 else None  # Only if we made real changes

    async def _llm_update(
        self, strategy: Strategy, performance: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Use LLM to suggest strategy parameter updates."""
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

            prompt = f"""You are a quantitative trading strategy optimizer.

Current strategy: {strategy.name}
Type: {strategy.type}
Current parameters: {json.dumps(strategy.parameters, indent=2)}

Recent performance (last 30 days):
- Total trades: {performance.get('total_trades', 0)}
- Win rate: {performance.get('win_rate', 0):.1%}
- Average win: ${performance.get('avg_win', 0):.2f}
- Average loss: ${performance.get('avg_loss', 0):.2f}
- Total P&L: ${performance.get('total_pnl', 0):.2f}
- Profit factor: {performance.get('profit_factor', 0):.2f}

Based on this data, suggest parameter adjustments to improve performance.
Return ONLY a JSON object with the parameter names and new values.
Only include parameters that should change. Example:
{{"risk_per_trade": 0.015, "stop_loss_pct": 0.03, "take_profit_pct": 0.06}}
"""

            response = await client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=500,
            )

            content = response.choices[0].message.content.strip()
            # Extract JSON from response
            if "```" in content:
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
                content = content.strip()

            updates = json.loads(content)
            updates["update_source"] = "llm"
            updates["last_auto_update"] = datetime.utcnow().isoformat()

            self.logger.info(f"LLM suggested updates: {updates}")
            return updates

        except Exception as e:
            self.logger.error(f"LLM update failed: {e}")
            # Fall back to performance-based update
            return await self._performance_update(strategy, performance)

    async def _bayesian_update(
        self, strategy: Strategy, performance: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Use Bayesian optimization to tune strategy parameters."""
        try:
            from scipy.optimize import minimize
            import numpy as np

            if performance.get("total_trades", 0) < 20:
                return None

            current_params = strategy.parameters or {}
            # Define parameter bounds
            bounds = {
                "risk_per_trade": (0.005, 0.05),
                "stop_loss_pct": (0.01, 0.1),
                "take_profit_pct": (0.02, 0.2),
                "max_position_size": (1000, 50000),
            }

            # Current values
            x0 = np.array([
                current_params.get("risk_per_trade", 0.02),
                current_params.get("stop_loss_pct", 0.05),
                current_params.get("take_profit_pct", 0.1),
            ])

            # Objective: maximize Sharpe-like ratio
            win_rate = performance.get("win_rate", 0.5)
            avg_win = performance.get("avg_win", 100)
            avg_loss = abs(performance.get("avg_loss", -100))

            def objective(params):
                risk, sl, tp = params
                # Expected value model
                expected_win = tp * win_rate
                expected_loss = sl * (1 - win_rate)
                ev = expected_win - expected_loss
                # Penalize extreme values
                penalty = abs(risk - 0.02) * 10 + abs(sl - tp/2) * 5
                return -(ev - penalty * risk)

            result = minimize(
                objective, x0,
                bounds=[(0.005, 0.05), (0.01, 0.1), (0.02, 0.2)],
                method='L-BFGS-B'
            )

            if result.success:
                updates = {
                    "risk_per_trade": round(float(result.x[0]), 4),
                    "stop_loss_pct": round(float(result.x[1]), 4),
                    "take_profit_pct": round(float(result.x[2]), 4),
                    "update_source": "bayesian",
                    "last_auto_update": datetime.utcnow().isoformat(),
                }
                self.logger.info(f"Bayesian optimization updates: {updates}")
                return updates

        except Exception as e:
            self.logger.error(f"Bayesian update failed: {e}")

        return await self._performance_update(strategy, performance)
