"""Ephemeral, authenticated test identities; no user credentials or real cases."""
import secrets
from pathlib import Path
from .enterprise_backend import EnterpriseBackend

def setup(directory):
    db=Path(directory)/"business.sqlite"
    b=EnterpriseBackend(db)
    password=secrets.token_urlsafe(24)
    b.auth.provision("requester",password,["read","request"],["MC-001"])
    b.auth.provision("reviewer",password,["read","approve"],["MC-001"])
    b.auth.provision("outsider",password,["read","request"],["MC-002"])
    requester=b.login("requester",password)
    reviewer=b.login("reviewer",password)
    outsider=b.login("outsider",password)
    return b,password,requester,reviewer,outsider
