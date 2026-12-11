import unittest

from business.errors import ServiceError
from tests.base import ServiceTestCase


class AuthTests(ServiceTestCase):
    def test_register_hashes_password(self):
        user = self.svc.auth.register_customer("Sara", "sara@test.pk", "secret-pass-1")
        self.assertNotIn("secret-pass-1", user.password_hash)
        self.assertEqual(user.role, "customer")

    def test_duplicate_email_rejected_case_insensitive(self):
        with self.assertRaises(ServiceError):
            self.svc.auth.register_customer("Ali 2", "ALI@test.pk", "password123")

    def test_weak_password_rejected(self):
        with self.assertRaises(ServiceError):
            self.svc.auth.register_customer("Sara", "sara@test.pk", "short")

    def test_invalid_email_rejected(self):
        with self.assertRaises(ServiceError):
            self.svc.auth.register_customer("Sara", "not-an-email", "password123")

    def test_login_success_and_failure(self):
        self.assertEqual(self.svc.auth.login("Ali@Test.pk", "password123").user_id, self.customer.user_id)
        with self.assertRaises(ServiceError):
            self.svc.auth.login("ali@test.pk", "wrong-password")
        with self.assertRaises(ServiceError):
            self.svc.auth.login("nobody@test.pk", "password123")

    def test_deactivated_rider_cannot_login(self):
        self.svc.auth.set_rider_active(self.rider.user_id, False)
        with self.assertRaises(ServiceError):
            self.svc.auth.login("rider1@test.pk", "password123")
        self.assertIsNone(self.svc.auth.get_user(self.rider.user_id))


if __name__ == "__main__":
    unittest.main()
