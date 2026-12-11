from models._base import build
from models.delivery import Delivery, DELIVERY_ASSIGNED


class DeliveryRepository:
    def __init__(self, db):
        self.db = db

    def create_for_order(self, order_id):
        self.db.execute("INSERT OR IGNORE INTO deliveries (order_id) VALUES (?)", (order_id,))

    def get_by_order(self, order_id):
        return build(Delivery, self.db.one("SELECT * FROM deliveries WHERE order_id = ?", (order_id,)))

    def assign(self, order_id, rider_id):
        """Atomically claim an unassigned delivery for a rider. Returns False if someone else got it first
        or the order is no longer 'Ready for Pickup'."""
        cur = self.db.execute(
            "UPDATE deliveries SET rider_id = ?, status = ?, updated_at = datetime('now') "
            "WHERE order_id = ? AND rider_id IS NULL AND status = 'Unassigned' "
            "AND EXISTS (SELECT 1 FROM orders o WHERE o.order_id = deliveries.order_id "
            "            AND o.status = 'Ready for Pickup')",
            (rider_id, DELIVERY_ASSIGNED, order_id),
        )
        return cur.rowcount == 1

    def set_status(self, order_id, status):
        self.db.execute(
            "UPDATE deliveries SET status = ?, updated_at = datetime('now') WHERE order_id = ?",
            (status, order_id),
        )
