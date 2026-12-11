from collections import OrderedDict

from business.errors import Forbidden, NotFound
from business.validation import clean_text, parse_money


class MenuService:
    def __init__(self, menu, restaurants):
        self.menu = menu
        self.restaurants = restaurants

    # ---- customer side ------------------------------------------------
    def get_item(self, item_id):
        item = self.menu.get(item_id)
        if not item:
            raise NotFound("That item is no longer on the menu.")
        return item

    def grouped_menu(self, restaurant_id, query=None):
        """Menu items grouped by category, in a stable order."""
        groups = OrderedDict()
        for item in self.menu.list_for_restaurant(restaurant_id, (query or "").strip() or None):
            groups.setdefault(item.category, []).append(item)
        return groups

    # ---- admin side ---------------------------------------------------
    @staticmethod
    def _require_restaurant(admin):
        if admin.restaurant_id is None:
            raise Forbidden("This admin account is not linked to a restaurant.")
        return admin.restaurant_id

    def _owned_item(self, admin, item_id):
        restaurant_id = self._require_restaurant(admin)
        item = self.menu.get(item_id)
        if not item or item.restaurant_id != restaurant_id:
            raise NotFound("Menu item not found.")
        return item

    @staticmethod
    def _clean(name, description, category, price):
        return (
            clean_text(name, "Item name", 80),
            clean_text(description, "Description", 200, required=False),
            clean_text(category, "Category", 40, required=False) or "General",
            parse_money(price, "Price"),
        )

    def list_for_admin(self, admin):
        return self.grouped_menu(self._require_restaurant(admin))

    def add_item(self, admin, name, description, category, price):
        restaurant_id = self._require_restaurant(admin)
        return self.menu.create(restaurant_id, *self._clean(name, description, category, price))

    def get_for_admin(self, admin, item_id):
        return self._owned_item(admin, item_id)

    def update_item(self, admin, item_id, name, description, category, price):
        self._owned_item(admin, item_id)
        self.menu.update(item_id, *self._clean(name, description, category, price))

    def set_available(self, admin, item_id, available):
        self._owned_item(admin, item_id)
        self.menu.set_available(item_id, available)

    def delete_item(self, admin, item_id):
        self._owned_item(admin, item_id)
        self.menu.delete(item_id)  # past orders keep their own copy of name and price
