from models._base import build
from models.restaurant import Restaurant


class RestaurantRepository:
    def __init__(self, db):
        self.db = db

    def create(self, name, address="", phone="", delivery_fee=0.0, min_order=0.0):
        cur = self.db.execute(
            "INSERT INTO restaurants (name, address, phone, delivery_fee, min_order) VALUES (?, ?, ?, ?, ?)",
            (name, address, phone, delivery_fee, min_order),
        )
        return cur.lastrowid

    def get(self, restaurant_id):
        if restaurant_id is None:
            return None
        row = self.db.one("SELECT * FROM restaurants WHERE restaurant_id = ?", (restaurant_id,))
        return build(Restaurant, row)

    def list_all(self):
        return [build(Restaurant, r) for r in self.db.all("SELECT * FROM restaurants ORDER BY name")]

    def update(self, restaurant_id, name, address, phone, delivery_fee, min_order):
        self.db.execute(
            "UPDATE restaurants SET name = ?, address = ?, phone = ?, delivery_fee = ?, min_order = ? "
            "WHERE restaurant_id = ?",
            (name, address, phone, delivery_fee, min_order, restaurant_id),
        )

    def set_open(self, restaurant_id, is_open):
        self.db.execute(
            "UPDATE restaurants SET is_open = ? WHERE restaurant_id = ?", (1 if is_open else 0, restaurant_id)
        )
