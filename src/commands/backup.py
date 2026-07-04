import typer

from src.schedules.backup import backup_db

app = typer.Typer()


@app.command()
def run_backup():
    backup_db()
