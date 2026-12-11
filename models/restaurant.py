from dataclasses import dataclass


@dataclass
class Restaurant:
    restaurant_id: int
    name: str
    address: str = ""
    phone: str = ""
    delivery_fee: float = 0.0
    min_order: float = 0.0
    is_open: int = 1
