"""Cart logic. The cart is a plain dict kept in the user's session:
    {"restaurant_id": 1, "items": {"<item_id>": quantity}}
Prices are NEVER stored in the cart - they are always read from the database."""
from dataclasses import dataclass, field
from typing import List, Optional

from business.errors import NotFound, ServiceError
from models.menu_item import MenuItem
from models.restaurant import Restaurant

MAX_QTY_PER_ITEM = 20


@dataclass
class CartLine:
    item: MenuItem
    quantity: int
    line_total: float


@dataclass
class CartSummary:
    restaurant: Optional[Restaurant] = None
    lines: List[CartLine] = field(default_factory=list)
    subtotal: float = 0.0
    delivery_fee: float = 0.0
    total: float = 0.0
    count: int = 0
    problems: List[str] = field(default_factory=list)
    below_minimum: bool = False

    @property
    def is_empty(self):
        return not self.lines

    @property
    def can_checkout(self):
        return bool(self.lines) and not self.problems and not self.below_minimum


class CartService:
    def __init__(self, menu, restaurants):
        self.menu = menu
        self.restaurants = restaurants

    # ---- pure cart operations (return a new cart dict) ----------------
    @staticmethod
    def _items(cart):
        return dict((cart or {}).get("items") or {})

    def add(self, cart, item_id, quantity=1):
        item = self.menu.get(item_id)
        if not item:
            raise NotFound("That item is no longer on the menu.")
        if not item.available:
            raise ServiceError(f"Sorry, {item.name} is sold out.")
        items = self._items(cart)
        if items and (cart or {}).get("restaurant_id") != item.restaurant_id:
            raise ServiceError("Your cart has items from another restaurant. Clear your cart first.")
        key = str(item_id)
        items[key] = min(MAX_QTY_PER_ITEM, items.get(key, 0) + max(1, int(quantity or 1)))
        return {"restaurant_id": item.restaurant_id, "items": items}

    def set_quantity(self, cart, item_id, quantity):
        items = self._items(cart)
        key = str(item_id)
        if key not in items:
            return cart
        if quantity is None or quantity <= 0:
            del items[key]
        else:
            items[key] = min(MAX_QTY_PER_ITEM, int(quantity))
        if not items:
            return None
        return {"restaurant_id": cart.get("restaurant_id"), "items": items}

    def remove(self, cart, item_id):
        return self.set_quantity(cart, item_id, 0)

    @staticmethod
    def count(cart):
        return sum(int(q) for q in ((cart or {}).get("items") or {}).values())

    # ---- summary (reads current prices and availability) --------------
    def summarize(self, cart):
        items = self._items(cart)
        if not items:
            return CartSummary()
        summary = CartSummary()
        restaurant = self.restaurants.get(cart.get("restaurant_id"))
        summary.restaurant = restaurant
        if restaurant is None:
            summary.problems.append("The restaurant for this cart no longer exists.")
            return summary
        if not restaurant.is_open:
            summary.problems.append("The restaurant is closed right now, so orders can't be placed.")

        try:
            ids = [int(k) for k in items]
        except ValueError:
            return CartSummary(problems=["Your cart is invalid. Please clear it and start again."])
        found = {m.item_id: m for m in self.menu.get_many(ids)}
        removed = False
        for key, qty in items.items():
            item = found.get(int(key))
            if item is None or item.restaurant_id != restaurant.restaurant_id:
                removed = True
                continue
            if not item.available:
                summary.problems.append(f"{item.name} is sold out. Please remove it from your cart.")
            qty = max(1, min(MAX_QTY_PER_ITEM, int(qty)))
            summary.lines.append(CartLine(item, qty, round(item.price * qty, 2)))
            summary.count += qty
        if removed:
            summary.problems.append("An item in your cart is no longer on the menu. Please clear your cart.")

        summary.subtotal = round(sum(line.line_total for line in summary.lines), 2)
        summary.delivery_fee = round(restaurant.delivery_fee, 2) if summary.lines else 0.0
        summary.total = round(summary.subtotal + summary.delivery_fee, 2)
        summary.below_minimum = bool(summary.lines) and summary.subtotal < restaurant.min_order
        return summary
