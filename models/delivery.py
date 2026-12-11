from dataclasses import dataclass
from typing import Optional

DELIVERY_UNASSIGNED = "Unassigned"
DELIVERY_ASSIGNED = "Assigned"
DELIVERY_OUT = "Out for Delivery"
DELIVERY_DELIVERED = "Delivered"
DELIVERY_CANCELLED = "Cancelled"


@dataclass
class Delivery:
    delivery_id: int
    order_id: int
    status: str = DELIVERY_UNASSIGNED
    rider_id: Optional[int] = None
    updated_at: str = ""
