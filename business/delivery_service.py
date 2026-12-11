from business.errors import Forbidden, NotFound, ServiceError
from models import delivery as dstatus
from models.order import DELIVERED, OUT
from models.user import ROLE_RIDER


class DeliveryService:
    def __init__(self, db, orders, deliveries, order_service):
        self.db = db
        self.orders = orders
        self.deliveries = deliveries
        self.order_service = order_service

    @staticmethod
    def _require_rider(user):
        if user.role != ROLE_RIDER:
            raise Forbidden("Only riders can do this.")

    def dashboard(self, rider):
        self._require_rider(rider)
        return {
            "active": self.orders.list_active_for_rider(rider.user_id),
            "available": self.orders.list_available_for_riders(),
            "history": self.orders.list_history_for_rider(rider.user_id),
        }

    def accept(self, rider, order_id):
        self._require_rider(rider)
        with self.db.tx():
            if not self.deliveries.assign(order_id, rider.user_id):
                raise ServiceError("Sorry, this delivery was already taken or is no longer available.")

    def pick_up(self, rider, order_id):
        self._require_rider(rider)
        delivery = self.deliveries.get_by_order(order_id)
        if not delivery or delivery.rider_id != rider.user_id:
            raise NotFound("Delivery not found.")
        if delivery.status != dstatus.DELIVERY_ASSIGNED:
            raise ServiceError("This delivery is not waiting for pickup.")
        self.order_service.change_status(rider, order_id, OUT)

    def mark_delivered(self, rider, order_id):
        self._require_rider(rider)
        delivery = self.deliveries.get_by_order(order_id)
        if not delivery or delivery.rider_id != rider.user_id:
            raise NotFound("Delivery not found.")
        if delivery.status != dstatus.DELIVERY_OUT:
            raise ServiceError("You must pick up the order before marking it delivered.")
        self.order_service.change_status(rider, order_id, DELIVERED)
