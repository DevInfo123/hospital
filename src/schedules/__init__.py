from apscheduler.schedulers.background import BackgroundScheduler

from src.schedules.backup import backup_db
from src.setup.setting import settings

scheduler = BackgroundScheduler(timezone="Africa/Dar_es_Salaam")

if settings.ALLOW_BACKUP:
    scheduler.add_job(
        backup_db,
        'cron',
        day_of_week='sun,thu',
        hour=int(settings.BACKUP_SCHEDULE),
        minute=0,
    )
    scheduler.start()
