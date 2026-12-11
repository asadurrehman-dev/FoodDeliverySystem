import unittest

from business.errors import Forbidden, NotFound, ServiceError
from tests.base import ServiceTestCase


class CartTests(ServiceTestCase):
    def test_totals_use_database_prices(self):
        cart = self.cart_with((self.burger, 2), (self.coffee, 1))
        summary = self.svc.carts.summarize(cart)
        self.assertEqual(summary.subtotal, 1250.0)
        self.assertEqual(summary.delivery_fee, 100.0)
        self.assertEqual(summary.total, 1350.0)
        self.assertTrue(summary.can_checkout)

    def test_cannot_mix_restaurants(self):
        cart = self.cart_with((self.burger, 1))
        with self.assertRaises(ServiceError):
            self.svc.carts.add(cart, self.other_item, 1)

    def test_unavailable_item_cannot_be_added(self):
        self.svc.menu.set_available(self.admin, self.coffee, False)
        with self.assertRaises(ServiceError):
            self.svc.carts.add(None, self.coffee, 1)

    def test_item_sold_out_after_adding_blocks_checkout(self):
        cart = self.cart_with((self.coffee, 2), (self.burger, 1))
        self.svc.menu.set_available(self.admin, self.coffee, False)
        summary = self.svc.carts.summarize(cart)
        self.assertFalse(summary.can_checkout)

    def test_below_minimum_order(self):
        cart = self.cart_with((self.coffee, 1))  # 250 >= 200 ok
        self.assertFalse(self.svc.carts.summarize(cart).below_minimum)
        self.svc.restaurants.update_settings(self.admin, "Test Cafe", "", "", "100", "1000")
        self.assertTrue(self.svc.carts.summarize(cart).below_minimum)

    def test_quantity_changes(self):
        cart = self.cart_with((self.burger, 1))
        cart = self.svc.carts.set_quantity(cart, self.burger, 3)
        self.assertEqual(self.svc.carts.count(cart), 3)
        self.assertIsNone(self.svc.carts.remove(cart, self.burger))


class OrderPlacementTests(ServiceTestCase):
    def test_place_order_saves_order_items_and_payment(self):
        order_id = self.place((self.burger, 2), (self.coffee, 1))
        order = self.svc.orders.get_for_customer(self.customer, order_id)
        self.assertEqual(order.status, "Pending")
        self.assertEqual(order.total, 1350.0)
        self.assertEqual(sorted(i.item_name for i in order.items), ["Burger", "Coffee"])
        self.assertEqual(order.payment_status, "Pending")
        self.assertEqual(order.payment_method, "Cash on Delivery")

    def test_order_keeps_price_after_menu_change(self):
        order_id = self.place((self.burger, 1))
        self.svc.menu.update_item(self.admin, self.burger, "Burger", "", "Food", "999")
        self.svc.menu.delete_item(self.admin, self.burger)
        order = self.svc.orders.get_for_customer(self.customer, order_id)
        self.assertEqual(order.items[0].price, 500.0)
        self.assertEqual(order.items[0].item_name, "Burger")

    def test_empty_cart_and_bad_details_rejected(self):
        with self.assertRaises(ServiceError):
            self.svc.orders.place_order(self.customer, None, "House 5, Street 2", "0333 1234567")
        cart = self.cart_with((self.burger, 1))
        with self.assertRaises(ServiceError):
            self.svc.orders.place_order(self.customer, cart, "x", "0333 1234567")
        with self.assertRaises(ServiceError):
            self.svc.orders.place_order(self.customer, cart, "House 5, Street 2", "abc")

    def test_closed_restaurant_blocks_order(self):
        cart = self.cart_with((self.burger, 1))
        self.svc.restaurants.set_open(self.admin, False)
        with self.assertRaises(ServiceError):
            self.svc.orders.place_order(self.customer, cart, "House 5, Street 2", "0333 1234567")

    def test_staff_cannot_place_orders(self):
        cart = self.cart_with((self.burger, 1))
        with self.assertRaises(Forbidden):
            self.svc.orders.place_order(self.rider, cart, "House 5, Street 2", "0333 1234567")

    def test_customer_sees_only_own_orders(self):
        order_id = self.place()
        stranger = self.svc.auth.register_customer("Bilal", "bilal@test.pk", "password123")
        with self.assertRaises(NotFound):
            self.svc.orders.get_for_customer(stranger, order_id)


class StatusWorkflowTests(ServiceTestCase):
    def test_full_lifecycle(self):
        order_id = self.place((self.burger, 1))
        self.to_ready(order_id)
        self.assertEqual(self.svc.orders.get_for_customer(self.customer, order_id).delivery_status, "Unassigned")

        self.svc.delivery.accept(self.rider, order_id)
        self.svc.delivery.pick_up(self.rider, order_id)
        order = self.svc.orders.get_for_customer(self.customer, order_id)
        self.assertEqual((order.status, order.delivery_status, order.rider_name), ("Out for Delivery", "Out for Delivery", "Rider One"))

        self.svc.delivery.mark_delivered(self.rider, order_id)
        order = self.svc.orders.get_for_customer(self.customer, order_id)
        self.assertEqual((order.status, order.delivery_status, order.payment_status), ("Delivered", "Delivered", "Paid"))

    def test_cannot_skip_steps(self):
        order_id = self.place()
        for bad in ("Preparing", "Ready for Pickup", "Out for Delivery", "Delivered"):
            with self.assertRaises(ServiceError):
                self.svc.orders.change_status(self.admin, order_id, bad)

    def test_admin_cannot_mark_delivered_or_out(self):
        order_id = self.place()
        self.to_ready(order_id)
        for bad in ("Out for Delivery", "Delivered"):
            with self.assertRaises(ServiceError):
                self.svc.orders.change_status(self.admin, order_id, bad)

    def test_other_restaurant_admin_cannot_touch_order(self):
        order_id = self.place()
        with self.assertRaises(NotFound):
            self.svc.orders.change_status(self.other_admin, order_id, "Accepted")

    def test_customer_can_cancel_only_while_pending(self):
        first = self.place()
        self.svc.orders.change_status(self.customer, first, "Cancelled")
        self.assertEqual(self.svc.orders.get_for_customer(self.customer, first).payment_status, "Cancelled")

        second = self.place()
        self.svc.orders.change_status(self.admin, second, "Accepted")
        with self.assertRaises(ServiceError):
            self.svc.orders.change_status(self.customer, second, "Cancelled")

    def test_finished_orders_cannot_change(self):
        order_id = self.place()
        self.svc.orders.change_status(self.admin, order_id, "Rejected")
        with self.assertRaises(ServiceError):
            self.svc.orders.change_status(self.admin, order_id, "Accepted")

    def test_customer_cannot_use_admin_transitions(self):
        order_id = self.place()
        with self.assertRaises(ServiceError):
            self.svc.orders.change_status(self.customer, order_id, "Accepted")


class DeliveryTests(ServiceTestCase):
    def test_only_one_rider_can_accept(self):
        order_id = self.place()
        self.to_ready(order_id)
        self.svc.delivery.accept(self.rider, order_id)
        with self.assertRaises(ServiceError):
            self.svc.delivery.accept(self.rider2, order_id)

    def test_cannot_accept_order_that_is_not_ready(self):
        order_id = self.place()
        with self.assertRaises(ServiceError):
            self.svc.delivery.accept(self.rider, order_id)

    def test_rider_cannot_touch_someone_elses_delivery(self):
        order_id = self.place()
        self.to_ready(order_id)
        self.svc.delivery.accept(self.rider, order_id)
        with self.assertRaises(NotFound):
            self.svc.delivery.pick_up(self.rider2, order_id)

    def test_cannot_deliver_before_pickup(self):
        order_id = self.place()
        self.to_ready(order_id)
        self.svc.delivery.accept(self.rider, order_id)
        with self.assertRaises(ServiceError):
            self.svc.delivery.mark_delivered(self.rider, order_id)

    def test_dashboard_lists(self):
        order_id = self.place()
        self.to_ready(order_id)
        board = self.svc.delivery.dashboard(self.rider)
        self.assertEqual([o.order_id for o in board["available"]], [order_id])
        self.svc.delivery.accept(self.rider, order_id)
        self.assertEqual(self.svc.delivery.dashboard(self.rider2)["available"], [])
        self.assertEqual([o.order_id for o in self.svc.delivery.dashboard(self.rider)["active"]], [order_id])

    def test_cancelling_ready_order_cancels_delivery(self):
        order_id = self.place()
        self.to_ready(order_id)
        self.svc.delivery.accept(self.rider, order_id)
        self.svc.orders.change_status(self.admin, order_id, "Cancelled")
        self.assertEqual(self.svc.delivery.dashboard(self.rider)["active"], [])
        with self.assertRaises(ServiceError):
            self.svc.delivery.pick_up(self.rider, order_id)


class MenuOwnershipTests(ServiceTestCase):
    def test_admin_cannot_edit_other_restaurants_item(self):
        with self.assertRaises(NotFound):
            self.svc.menu.update_item(self.admin, self.other_item, "Tea", "", "Drinks", "1")

    def test_invalid_price_rejected(self):
        for bad in ("0", "-5", "abc", "nan", ""):
            with self.assertRaises(ServiceError):
                self.svc.menu.add_item(self.admin, "Thing", "", "", bad)

    def test_search(self):
        names = [i.name for items in self.svc.menu.grouped_menu(self.restaurant_id, "burg").values() for i in items]
        self.assertEqual(names, ["Burger"])
        self.assertEqual(self.svc.menu.grouped_menu(self.restaurant_id, "%"), {})


if __name__ == "__main__":
    unittest.main()
