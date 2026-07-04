from . import backup
from . import push_ldif
import typer

app = typer.Typer()
app.add_typer(backup.app, name="backup")
app.add_typer(push_ldif.app, name="ldap")
