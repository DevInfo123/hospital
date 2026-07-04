import datetime
from dataclasses import dataclass


@dataclass
class LastLoginData:
    guid: str
    last_login: datetime
