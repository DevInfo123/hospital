import typer

from src.setup.ldap import LDAPManager

app = typer.Typer()


@app.command()
def push_ldif(ldif_file_path: str):
    """Push the LDIF file entries to the LDAP directory."""
    ldap_manager = LDAPManager()
    ldap_manager.connect()
    ldap_manager.push_ldif_file(ldif_file_path)
