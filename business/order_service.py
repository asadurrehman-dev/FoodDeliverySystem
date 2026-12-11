"""Order placement and the order-status workflow."""
from business.errors import Forbidden, NotFound, ServiceError
from business.timeutil import local_day_start_utc
from business.validation import clean_phone, clean_text
from models import delivery as dstatus
from models.order import (
    ACTIVE_STATUSES, CANCELLED, DELIVERED, FINAL_STATUSES, OUT, READY, REJECTED, ROLE_PERMISSIONS,
)
from models.user import ROLE_ADMIN, ROLE_CUSTOMER, ROLE_RIDER

PAYMENT_METHOD = "Cash on Delivery"


class OrderService:
    def __init__(self, db, orders, deliveries, carts, timezone="UTC"):
        self.db = db
        self.orders = orders
        self.deliveries = deliveries
        self.carts = carts
        self.timezone = timezone

    # ---- customer: placing and viewing ---------------------------------
    def place_order(self, customer, cart, address, phone, notes=""):
        if customer.role != ROLE_CUSTOMER:
            raise Forbidden("Only customers can place orders.")
        address = clean_text(address, "Delivery address", 300)
        if len(address) < 5:
            raise ServiceError("Please enter a complete delivery address.")
        phone = clean_phone(phone)
        notes = clean_text(notes, "Notes", 300, required=False)

        summary = self.carts.summarize(cart)
        if summary.is_empty:
            raise ServiceError("Your cart is empty.")
        if summary.problems:
            raise ServiceError(summary.problems[0])
        if summary.below_minimum:
            raise ServiceError("Your order is below the restaurant's minimum order amount.")

        with self.db.tx():  # order + items + payment are saved together or not at all
            order_id = self.orders.create(
                customer.user_id, summary.restaurant.restaurant_id, summary.subtotal,
                summary.delivery_fee, summary.total, address, phone, notes,
            )
            self.orders.add_items(
                order_id,
                [(ln.item.item_id, ln.item.name, ln.quantity, ln.item.price) for ln in summary.lines],
            )
            self.orders.create_payment(order_id, summary.total, PAYMENT_METHOD)
        return order_id

    def get_for_customer(self, customer, order_id):
        order = self.orders.get(order_id)
        if not order or order.customer_id != customer.user_id:
            raise NotFound("Order not found.")
        return order

    def history_for_customer(self, customer, limit=50):
        return self.orders.list_for_customer(customer.user_id, limit)

    # ---- restaurant admin ------------------------------------------------
    @staticmethod
    def _restaurant_id(admin):
        if admin.restaurant_id is None:
            raise Forbidden("This admin account is not linked to a restaurant.")
        return admin.restaurant_id

    def board_for_admin(self, admin, tab="active"):
        rid = self._restaurant_id(admin)
        if tab == "history":
            return self.orders.list_for_restaurant(rid, FINAL_STATUSES, newest_first=True, limit=100)
        return self.orders.list_for_restaurant(rid, ACTIVE_STATUSES)

    def pending_count(self, admin):
        return self.orders.pending_count(self._restaurant_id(admin))

    def live_version(self, admin):
        rid = self._restaurant_id(admin)
        return {"pending": self.orders.pending_count(rid), "version": self.orders.version(rid)}

    def stats_for_admin(self, admin):
        rid = self._restaurant_id(admin)
        stats = self.orders.stats(rid, local_day_start_utc(self.timezone))
        stats["pending"] = self.orders.pending_count(rid)
        return stats

    # ---- the status workflow (shared by customer, admin and rider) -----
    def _check_access(self, actor, order):
        if actor.role == ROLE_CUSTOMER:
            if order.customer_id != actor.user_id:
                raise NotFound("Order not found.")
        elif actor.role == ROLE_ADMIN:
            if actor.restaurant_id is None or order.restaurant_id != actor.restaurant_id:
                raise NotFound("Order not found.")
        elif actor.role == ROLE_RIDER:
            delivery = self.deliveries.get_by_order(order.order_id)
            if not delivery or delivery.rider_id != actor.user_id:
                raise Forbidden("This delivery is not assigned to you.")
        else:
            raise Forbidden("Not allowed.")

    def change_status(self, actor, order_id, new_status):
        order = self.orders.get(order_id)
        if not order:
            raise NotFound("Order not found.")
        self._check_access(actor, order)
        if (order.status, new_status) not in ROLE_PERMISSIONS.get(actor.role, set()):
            raise ServiceError(f"An order that is '{order.status}' cannot be changed to '{new_status}'.")

        with self.db.tx():
            if not self.orders.update_status(order_id, order.status, new_status):
                raise ServiceError("This order was just updated by someone else. Please refresh and try again.")
            # Keep delivery and payment records consistent with the order status.
            if new_status == READY:
                self.deliveries.create_for_order(order_id)
            elif new_status == OUT:
                self.deliveries.set_status(order_id, dstatus.DELIVERY_OUT)
            elif new_status == DELIVERED:
                self.deliveries.set_status(order_id, dstatus.DELIVERY_DELIVERED)
                self.orders.mark_paid(order_id)  # cash is collected by the rider on delivery
            elif new_status in (CANCELLED, REJECTED):
                self.deliveries.set_status(order_id, dstatus.DELIVERY_CANCELLED)
                self.orders.cancel_payment(order_id)
