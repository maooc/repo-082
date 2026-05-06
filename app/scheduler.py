import logging
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
import pytz

from app.database import AsyncSessionLocal
from app.services import revoke_expired_grants

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()

async def scheduled_revocation_task():
    logger.info(f"Running scheduled expiration revocation at {datetime.utcnow()}")
    try:
        async with AsyncSessionLocal() as session:
            revoked_count = await revoke_expired_grants(session, force_check=True)
            if revoked_count > 0:
                logger.info(f"Revoked {revoked_count} expired grants")
            else:
                logger.info("No expired grants found")
    except Exception as e:
        logger.error(f"Error in scheduled revocation task: {str(e)}")

def start_scheduler():
    scheduler.add_job(
        scheduled_revocation_task,
        trigger=IntervalTrigger(hours=1, timezone=pytz.UTC),
        id="expired_grants_revocation",
        name="Revoke expired grants every hour",
        replace_existing=True
    )
    scheduler.start()
    logger.info("Scheduler started - expiration revocation job scheduled hourly")

def stop_scheduler():
    scheduler.shutdown()
    logger.info("Scheduler stopped")
