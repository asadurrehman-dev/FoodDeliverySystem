from dataclasses import dataclass
from typing import Optional

ROLE_CUSTOMER = "customer"
ROLE_ADMIN = "admin"
ROLE_RIDER = "rider"
ROLES = (ROLE_CUSTOMER, ROLE_ADMIN, ROLE_RIDER)


@dataclass
class User:
    user_id: int
    name: str
    email: str
    password_hash: str
    role: str
    phone: str = ""
    address: str = ""
    restaurant_id: Optional[int] = None
    is_active: int = 1
    created_at: str = ""
