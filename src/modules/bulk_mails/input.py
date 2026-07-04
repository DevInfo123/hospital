from typing import Optional

import strawberry


@strawberry.input(description="BulkMail Input")
class BulkMailInput:
    guid: Optional[str] = None
    name: str
    code: Optional[str] = None
    mails: str
