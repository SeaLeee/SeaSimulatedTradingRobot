"""Scheduler service - manages periodic robot execution."""

from datetime import datetime
from typing import Dict
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session
from app.models.robot import Robot, RobotState, RobotType
from app.core.robot_factory import RobotFactory
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger("scheduler")


class SchedulerService:
    """Service to schedule and run robots periodically."""

    def __init__(self):
        self.scheduler = AsyncIOScheduler(timezone=settings.SCHEDULER_TIMEZONE)
        self._active_jobs: Dict[int, str] = {}  # robot_id -> job_id

    def start(self):
        """Start the scheduler."""
        if not self.scheduler.running:
            # Add default jobs
            self.scheduler.add_job(
                self._run_active_robots,
                CronTrigger(
                    hour=f"{settings.MARKET_OPEN_HOUR}-{settings.MARKET_CLOSE_HOUR}",
                    minute="*/5",  # Every 5 minutes during market hours
                    day_of_week="mon-fri",
                ),
                id="run_active_robots",
                name="Run Active Robots",
                replace_existing=True,
            )

            # Daily portfolio snapshot at market close
            self.scheduler.add_job(
                self._take_daily_snapshots,
                CronTrigger(
                    hour=settings.MARKET_CLOSE_HOUR,
                    minute=settings.MARKET_CLOSE_MINUTE + 5,
                    day_of_week="mon-fri",
                ),
                id="daily_snapshots",
                name="Daily Portfolio Snapshots",
                replace_existing=True,
            )

            # Strategy performance update - daily
            self.scheduler.add_job(
                self._update_strategy_performance,
                CronTrigger(hour=settings.MARKET_CLOSE_HOUR + 1, day_of_week="mon-fri"),
                id="update_performance",
                name="Update Strategy Performance",
                replace_existing=True,
            )

            # Health check every minute
            self.scheduler.add_job(
                self._health_check,
                IntervalTrigger(minutes=1),
                id="health_check",
                name="Robot Health Check",
                replace_existing=True,
            )

            self.scheduler.start()
            logger.info("Scheduler started")

    def stop(self):
        """Stop the scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            logger.info("Scheduler stopped")

    def add_intraday_job(self, robot_id: int, interval_seconds: int):
        """Add a high-frequency job for intraday robots."""
        job_id = f"intraday_{robot_id}"
        self.scheduler.add_job(
            self._run_single_robot,
            IntervalTrigger(seconds=interval_seconds),
            id=job_id,
            name=f"Intraday Robot {robot_id}",
            args=[robot_id],
            replace_existing=True,
        )
        self._active_jobs[robot_id] = job_id
        logger.info(f"Intraday job added for robot {robot_id} (every {interval_seconds}s)")

    def remove_robot_job(self, robot_id: int):
        """Remove a robot's scheduled job."""
        job_id = self._active_jobs.pop(robot_id, None)
        if job_id:
            try:
                self.scheduler.remove_job(job_id)
                logger.info(f"Removed job for robot {robot_id}")
            except Exception:
                pass

    async def _run_active_robots(self):
        """Run all active robots."""
        async with async_session() as db:
            try:
                result = await db.execute(
                    select(Robot).where(
                        Robot.is_active == True,
                        Robot.state.in_([RobotState.RUNNING, RobotState.IDLE]),
                        Robot.type != RobotType.INTRADAY,  # Intraday has own schedule
                    )
                )
                robots = result.scalars().all()

                for robot_model in robots:
                    try:
                        robot = RobotFactory.create(robot_model, db)
                        await robot.process()
                        robot_model.last_heartbeat = datetime.utcnow()
                    except Exception as e:
                        logger.error(f"Error running robot {robot_model.name}: {e}")
                        robot_model.state = RobotState.ERROR

                await db.commit()
            except Exception as e:
                logger.error(f"Error in _run_active_robots: {e}")
                await db.rollback()

    async def _run_single_robot(self, robot_id: int):
        """Run a single robot by ID."""
        async with async_session() as db:
            try:
                result = await db.execute(
                    select(Robot).where(Robot.id == robot_id, Robot.is_active == True)
                )
                robot_model = result.scalar_one_or_none()
                if not robot_model:
                    return

                robot = RobotFactory.create(robot_model, db)
                await robot.process()
                robot_model.last_heartbeat = datetime.utcnow()
                await db.commit()
            except Exception as e:
                logger.error(f"Error running robot {robot_id}: {e}")
                await db.rollback()

    async def _take_daily_snapshots(self):
        """Take daily portfolio snapshots for all active robots."""
        async with async_session() as db:
            try:
                result = await db.execute(
                    select(Robot).where(Robot.is_active == True)
                )
                robots = result.scalars().all()

                for robot_model in robots:
                    try:
                        robot = RobotFactory.create(robot_model, db)
                        await robot.take_portfolio_snapshot()
                    except Exception as e:
                        logger.error(f"Snapshot error for robot {robot_model.name}: {e}")

                await db.commit()
                logger.info(f"Daily snapshots taken for {len(robots)} robots")
            except Exception as e:
                logger.error(f"Error in daily snapshots: {e}")
                await db.rollback()

    async def _update_strategy_performance(self):
        """Update performance metrics for all strategies."""
        from app.services.monitoring import monitoring_service
        async with async_session() as db:
            try:
                await monitoring_service.update_all_strategy_performance(db)
                await db.commit()
                logger.info("Strategy performance updated")
            except Exception as e:
                logger.error(f"Error updating strategy performance: {e}")
                await db.rollback()

    async def _health_check(self):
        """Check robot health and report issues."""
        async with async_session() as db:
            try:
                result = await db.execute(
                    select(Robot).where(
                        Robot.is_active == True,
                        Robot.state == RobotState.RUNNING,
                    )
                )
                robots = result.scalars().all()

                for robot in robots:
                    if robot.last_heartbeat:
                        since_heartbeat = (datetime.utcnow() - robot.last_heartbeat).seconds
                        if since_heartbeat > 600:  # 10 minutes
                            logger.warning(
                                f"Robot '{robot.name}' hasn't sent heartbeat for "
                                f"{since_heartbeat}s"
                            )
            except Exception as e:
                logger.error(f"Health check error: {e}")

    def get_jobs_info(self) -> list:
        """Get information about all scheduled jobs."""
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
                "trigger": str(job.trigger),
            })
        return jobs


# Singleton
scheduler_service = SchedulerService()
