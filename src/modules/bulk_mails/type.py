from typing import Optional

import strawberry


@strawberry.type(description="BulkMail Node")
class BulkMailNode:
    guid: str
    name: str
    code: str
    mails: str
