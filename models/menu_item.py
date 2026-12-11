from dataclasses import dataclass


@dataclass
class MenuItem:
    item_id: int
    restaurant_id: int
    name: str
    price: float
    description: str = ""
    category: str = "General"
    available: int = 1
