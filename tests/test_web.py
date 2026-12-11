"""End-to-end web integration tests through the Flask application."""
import os
import tempfile
import unittest

from app import create_app
from container import ServiceContainer
from data_access.database import Database


class WebTestCase(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite3")
        os.close(fd)
        self.app = create_app({"DATABASE": self.path, "TESTING": True, "SECRET_KEY": "test-secret"})
        db = Database(self.path)
        svc = ServiceContainer(db)
        rid = svc.restaurants_repo.create("Test Cafe", "Main Road", "0300 1234567", delivery_fee=100, min_order=200)
        admin = svc.auth.create_admin("Owner", "owner@test.pk", "password123", rid)
        svc.auth.create_rider("Rider", "rider@test.pk", "password123", "0301 1111111")
        self.customer = svc.auth.register_customer("Customer", "customer@test.pk", "password123", "0333 1111111", "Street 1")
        self.item_id = svc.menu.add_item(admin, "Burger", "Beef", "Food", "500")
        db.close()

    def tearDown(self):
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.path + suffix)
            except FileNotFoundError:
                pass

    def browser(self):
        client = self.app.test_client()
        with client.session_transaction() as s:
            s["_csrf"] = "tok"
        return client

    def post(self, client, url, data=None, **kw):
        with client.session_transaction() as s:
            s["_csrf"] = "tok"
        return client.post(url, data={"_csrf": "tok", **(data or {})}, **kw)

    def login(self, client, email, password="password123"):
        return self.post(client, "/login", {"email": email, "password": password})

    def test_homepage_loads(self):
        client = self.browser()
        resp = client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Test Cafe", resp.data)

    def test_login_and_logout(self):
        client = self.browser()
        resp = self.login(client, "customer@test.pk")
        self.assertEqual(resp.status_code, 302)
        resp = client.get("/orders")
        self.assertEqual(resp.status_code, 200)

        # Logout
        resp = self.post(client, "/logout")
        self.assertEqual(resp.status_code, 302)
        resp = client.get("/orders")
        self.assertEqual(resp.status_code, 302)  # redirected to login

    def test_add_to_cart_and_view(self):
        client = self.browser()
        self.post(client, "/cart/add", {"item_id": self.item_id})
        resp = client.get("/cart")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Burger", resp.data)


if __name__ == "__main__":
    unittest.main()
