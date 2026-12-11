"""Order model plus the order-status workflow (the single source of truth for transitions)."""
from dataclasses import dataclass, field
from typing import List, Optional

PENDING = "Pending"
ACCEPTED = "Accepted"
PREPARING = "Preparing"
READY = "Ready for Pickup"
OUT = "Out for Delivery"
DELIVERED = "Delivered"
REJECTED = "Rejected"
CANCELLED = "Cancelled"

ALL_STATUSES = (PENDING, ACCEPTED, PREPARING, READY, OUT, DELIVERED, REJECTED, CANCELLED)
TRACK_STEPS = (PENDING, ACCEPTED, PREPARING, READY, OUT, DELIVERED)
ACTIVE_STATUSES = (PENDING, ACCEPTED, PREPARING, READY, OUT)
FINAL_STATUSES = (DELIVERED, REJECTED, CANCELLED)

# What the restaurant admin may do from each status: (new_status, button label, css style)
ADMIN_ACTIONS = {
    PENDING: [(ACCEPTED, "Accept", "primary"), (REJECTED, "Reject", "danger")],
    ACCEPTED: [(PREPARING, "Start preparing", "primary"), (CANCELLED, "Cancel", "danger")],
    PREPARING: [(READY, "Mark ready", "primary"), (CANCELLED, "Cancel", "danger")],
    READY: [(CANCELLED, "Cancel", "danger")],
}

# Which (current, new) transitions each role is allowed to perform.
ROLE_PERMISSIONS = {
    "customer": {(PENDING, CANCELLED)},
    "admin": {(cur, new) for cur, acts in ADMIN_ACTIONS.items() for new, _, _ in acts},
    "rider": {(READY, OUT), (OUT, DELIVERED)},
}


@dataclass
class OrderItem:
    order_item_id: int
    order_id: int
    item_name: str
    quantity: int
    price: float
    item_id: Optional[int] = None

    @property
    def line_total(self):
        return round(self.quantity * self.price, 2)


@dataclass
class Order:
    order_id: int
    customer_id: int
    restaurant_id: int
    subtotal: float
    delivery_fee: float
    total: float
    status: str
    delivery_address: str
    phone: str
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""
    # Joined / derived fields
    customer_name: str = ""
    customer_phone: str = ""
    restaurant_name: str = ""
    delivery_status: Optional[str] = None
    rider_id: Optional[int] = None
    rider_name: Optional[str] = None
    rider_phone: Optional[str] = None
    payment_status: Optional[str] = None
    payment_method: Optional[str] = None
    items: List[OrderItem] = field(default_factory=list)

    @property
    def is_active(self):
        return self.status in ACTIVE_STATUSES
