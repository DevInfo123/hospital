from typing import Optional

import strawberry


@strawberry.type(description="Invoice Item Node")
class InvoiceItemsNode:
    guid: str
    name: str
    quantity: int
    price: float
    total_amount: float
