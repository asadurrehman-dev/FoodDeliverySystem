from business.errors import Forbidden, NotFound
from business.validation import clean_phone, clean_text, parse_money


class RestaurantService:
    def __init__(self, restaurants):
        self.restaurants = restaurants

    def list_all(self):
        return self.restaurants.list_all()

    def get(self, restaurant_id):
        restaurant = self.restaurants.get(restaurant_id)
        if not restaurant:
            raise NotFound("Restaurant not found.")
        return restaurant

    def for_admin(self, admin):
        if admin.restaurant_id is None:
            raise Forbidden("This admin account is not linked to a restaurant.")
        return self.get(admin.restaurant_id)

    def update_settings(self, admin, name, address, phone, delivery_fee, min_order):
        restaurant = self.for_admin(admin)
        self.restaurants.update(
            restaurant.restaurant_id,
            clean_text(name, "Restaurant name", 80),
            clean_text(address, "Address", 200, required=False),
            clean_phone(phone, required=False),
            parse_money(delivery_fee, "Delivery fee", allow_zero=True),
            parse_money(min_order, "Minimum order", allow_zero=True),
        )

    def set_open(self, admin, is_open):
        restaurant = self.for_admin(admin)
        self.restaurants.set_open(restaurant.restaurant_id, is_open)
