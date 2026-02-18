"""Robot factory - creates the appropriate robot instance based on type."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.robot import Robot, RobotType
from app.core.robot_base import BaseRobot
from app.core.stock_robot import StockRobot
from app.core.options_robot import OptionsRobot
from app.core.mixed_robot import MixedRobot
from app.core.winrate_robot import WinRateRobot
from app.core.self_updating_robot import SelfUpdatingRobot
from app.core.intraday_robot import IntradayRobot


class RobotFactory:
    """Factory to create the appropriate robot instance."""

    _robot_map = {
        RobotType.STOCK: StockRobot,
        RobotType.OPTIONS: OptionsRobot,
        RobotType.MIXED: MixedRobot,
        RobotType.WINRATE: WinRateRobot,
        RobotType.SELF_UPDATING: SelfUpdatingRobot,
        RobotType.INTRADAY: IntradayRobot,
    }

    @classmethod
    def create(cls, robot: Robot, db: AsyncSession) -> BaseRobot:
        """Create a robot instance based on its type."""
        robot_class = cls._robot_map.get(robot.type)
        if not robot_class:
            raise ValueError(f"Unknown robot type: {robot.type}")
        return robot_class(robot, db)

    @classmethod
    def get_supported_types(cls) -> list:
        """Get list of supported robot types."""
        return [t.value for t in RobotType]
