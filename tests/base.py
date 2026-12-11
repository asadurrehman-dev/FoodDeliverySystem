import os
import tempfile
import unittest

from container import ServiceContainer
from data_access.database import Database


class ServiceTestCase(unittest.TestCase):
    """Fresh temporary database + wired services for every test."""

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite3")
        os.close(fd)
        self.db = Database(self.path)
        self.db.init_schema()
        self.svc = ServiceContainer(self.db, "Asia/Karachi")

        self.restaurant_id = self.svc.restaurants_repo.create(
            "Test Cafe", "Main Road", "0300 1234567", delivery_fee=100, min_order=200
        )
        self.other_restaurant_id = self.svc.restaurants_repo.create("Other Cafe", delivery_fee=50)
        self.admin = self.svc.auth.create_admin("Owner", "owner@test.pk", "password123", self.restaurant_id)
        self.other_admin = self.svc.auth.create_admin(
            "Other Owner", "other@test.pk", "password123", self.other_restaurant_id
        )
        self.rider = self.svc.auth.create_rider("Rider One", "rider1@test.pk", "password123", "0301 1111111")
        self.rider2 = self.svc.auth.create_rider("Rider Two", "rider2@test.pk", "password123", "0302 2222222")
        self.customer = self.svc.auth.register_customer("Ali", "ali@test.pk", "password123", "0333 1234567")

        self.burger = self.svc.menu.add_item(self.admin, "Burger", "Beef", "Food", "500")
        self.coffee = self.svc.menu.add_item(self.admin, "Coffee", "", "Drinks", "250")
        self.other_item = self.svc.menu.add_item(self.other_admin, "Tea", "", "Drinks", "100")

    def tearDown(self):
        self.db.close()
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.path + suffix)
            except FileNotFoundError:
                pass

    # helpers
    def cart_with(self, *pairs):
        cart = None
        for item_id, qty in pairs:
            cart = self.svc.carts.add(cart, item_id, qty)
        return cart

    def place(self, *pairs):
        cart = self.cart_with(*(pairs or [(self.burger, 1)]))
        return self.svc.orders.place_order(self.customer, cart, "House 5, Street 2", "0333 1234567")

    def to_ready(self, order_id):
        self.svc.orders.change_status(self.admin, order_id, "Accepted")
        self.svc.orders.change_status(self.admin, order_id, "Preparing")
        self.svc.orders.change_status(self.admin, order_id, "Ready for Pickup")
