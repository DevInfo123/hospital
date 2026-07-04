import os
import datetime
import subprocess
import gzip
import shutil

from src.helpers.others import tz_now
from src.setup.setting import settings


def backup_db():
    try:
        if not settings.ALLOW_BACKUP:
            print("Backup is Disabled")
            return "Backup is Disabled"

        now = tz_now()
        year = now.strftime("%Y")
        month = now.strftime("%m")
        day = now.strftime("%d")
        hour = now.strftime("%H")
        print("Backup is Started")
        timestamp = f"{year}-{month}-{day}-{hour}"

        backup_dir = os.path.join(settings.BACKUP_DIR, year)
        os.makedirs(backup_dir, exist_ok=True)

        sql_filename = os.path.join(backup_dir, f"{timestamp}.sql")
        gz_filename = os.path.join(backup_dir, f"{settings.PROJECT_NAME}{timestamp}.sql.gz")

        cmd = [
            "mysqldump",
            "-h", settings.DB_SERVER,
            "-P", str(settings.DB_PORT),
            "-u", settings.DB_USER,
            f"--password={settings.DB_PASSWORD}",
            "--databases", settings.DB_NAME,
            "--result-file", sql_filename,
        ]

        subprocess.run(cmd, check=True)
        print(f"Backup successful: {sql_filename}")

        with open(sql_filename, 'rb') as f_in:
            with gzip.open(gz_filename, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)

        os.remove(sql_filename)
        print(f"Backup compressed: {gz_filename}")

        clean_old_backups(settings.BACKUP_DIR, int(settings.OLD_DB_MONTHS))

        if settings.REMOTE_BACKUP_HOST:
            send_backup_via_rsync(gz_filename)

        return f"Backup compressed: {gz_filename}"

    except Exception as e:
        print(f"Backup failed: {e}")
        return f"Backup failed: {e}"


def clean_old_backups(base_backup_dir, old_months):
    """Remove .gz backups older than old_months from backup folder"""
    now = datetime.datetime.now()
    max_age = datetime.timedelta(days=old_months * 30)  # Rough approximation: 1 month = 30 days

    for year_dir in os.listdir(base_backup_dir):
        year_path = os.path.join(base_backup_dir, year_dir)
        if not os.path.isdir(year_path):
            continue

        for filename in os.listdir(year_path):
            if not filename.endswith('.gz'):
                continue

            file_path = os.path.join(year_path, filename)
            file_mtime = datetime.datetime.fromtimestamp(os.path.getmtime(file_path))

            if now - file_mtime > max_age:
                print(f"Deleting old backup: {file_path}")
                os.remove(file_path)


def send_backup_via_rsync(backup_file):
    """Send a backup file to the configured remote host over rsync/SSH."""
    try:
        remote_path = f"{settings.REMOTE_BACKUP_USER}@{settings.REMOTE_BACKUP_HOST}:{settings.REMOTE_BACKUP_PATH}/"
        cmd = [
            "rsync",
            "-avz",
            "-e", f"ssh -p {settings.REMOTE_BACKUP_PORT or 22}",
            backup_file,
            remote_path
        ]
        subprocess.check_call(cmd)
        return True
    except subprocess.CalledProcessError as e:
        print(f"rsync failed: {e}")
        return False
