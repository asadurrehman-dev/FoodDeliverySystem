from models._base import build
from models.order import Order, OrderItem

_BASE_SELECT = """
SELECT o.*,
       u.name  AS customer_name,  u.phone AS customer_phone,
       r.name  AS restaurant_name,
       d.status AS delivery_status, d.rider_id AS rider_id,
       rd.name AS rider_name,     rd.phone AS rider_phone,
       p.status AS payment_status, p.payment_method AS payment_method
FROM orders o
JOIN users u        ON u.user_id = o.customer_id
JOIN restaurants r  ON r.restaurant_id = o.restaurant_id
LEFT JOIN deliveries d ON d.order_id = o.order_id
LEFT JOIN users rd     ON rd.user_id = d.rider_id
LEFT JOIN payments p   ON p.order_id = o.order_id
"""


class OrderRepository:
    def __init__(self, db):
        self.db = db

    # ---- writes -------------------------------------------------------
    def create(self, customer_id, restaurant_id, subtotal, delivery_fee, total, address, phone, notes):
        cur = self.db.execute(
            "INSERT INTO orders (customer_id, restaurant_id, subtotal, delivery_fee, total, "
            "delivery_address, phone, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (customer_id, restaurant_id, subtotal, delivery_fee, total, address, phone, notes),
        )
        return cur.lastrowid

    def add_items(self, order_id, lines):
        """lines: iterable of (item_id, item_name, quantity, unit_price)."""
        self.db.conn.executemany(
            "INSERT INTO order_items (order_id, item_id, item_name, quantity, price) VALUES (?, ?, ?, ?, ?)",
            [(order_id, i, n, q, p) for i, n, q, p in lines],
        )

    def create_payment(self, order_id, amount, method):
        self.db.execute(
            "INSERT INTO payments (order_id, amount, payment_method) VALUES (?, ?, ?)", (order_id, amount, method)
        )

    def update_status(self, order_id, expected, new):
        """Compare-and-swap: only succeeds if the order is still in the status we think it is."""
        cur = self.db.execute(
            "UPDATE orders SET status = ?, updated_at = datetime('now') WHERE order_id = ? AND status = ?",
            (new, order_id, expected),
        )
        return cur.rowcount == 1

    def mark_paid(self, order_id):
        self.db.execute(
            "UPDATE payments SET status = 'Paid', paid_at = datetime('now') WHERE order_id = ? AND status = 'Pending'",
            (order_id,),
        )

    def cancel_payment(self, order_id):
        self.db.execute("UPDATE payments SET status = 'Cancelled' WHERE order_id = ? AND status = 'Pending'", (order_id,))

    # ---- reads --------------------------------------------------------
    def _fetch(self, where="", params=(), order_by="o.created_at DESC", limit=None):
        sql = _BASE_SELECT + (f" WHERE {where}" if where else "") + f" ORDER BY {order_by}"
        if limit:
            sql += f" LIMIT {int(limit)}"
        orders = [build(Order, r) for r in self.db.all(sql, params)]
        self._attach_items(orders)
        return orders

    def _attach_items(self, orders):
        if not orders:
            return
        by_id = {o.order_id: o for o in orders}
        marks = ",".join("?" * len(by_id))
        rows = self.db.all(
            f"SELECT * FROM order_items WHERE order_id IN ({marks}) ORDER BY order_item_id", list(by_id)
        )
        for row in rows:
            by_id[row["order_id"]].items.append(build(OrderItem, row))

    def get(self, order_id):
        found = self._fetch("o.order_id = ?", (order_id,))
        return found[0] if found else None

    def list_for_customer(self, customer_id, limit=50):
        return self._fetch("o.customer_id = ?", (customer_id,), "o.created_at DESC, o.order_id DESC", limit)

    def list_for_restaurant(self, restaurant_id, statuses, newest_first=False, limit=None):
        marks = ",".join("?" * len(statuses))
        order_by = "o.created_at DESC, o.order_id DESC" if newest_first else "o.created_at ASC, o.order_id ASC"
        return self._fetch(
            f"o.restaurant_id = ? AND o.status IN ({marks})", (restaurant_id, *statuses), order_by, limit
        )

    def list_available_for_riders(self):
        return self._fetch(
            "o.status = 'Ready for Pickup' AND d.status = 'Unassigned' AND d.rider_id IS NULL",
            order_by="o.updated_at ASC",
        )

    def list_active_for_rider(self, rider_id):
        return self._fetch(
            "d.rider_id = ? AND d.status IN ('Assigned', 'Out for Delivery')", (rider_id,), "o.updated_at ASC"
        )

    def list_history_for_rider(self, rider_id, limit=15):
        return self._fetch("d.rider_id = ? AND d.status = 'Delivered'", (rider_id,), "o.updated_at DESC", limit)

    def pending_count(self, restaurant_id):
        row = self.db.one(
            "SELECT COUNT(*) AS c FROM orders WHERE restaurant_id = ? AND status = 'Pending'", (restaurant_id,)
        )
        return row["c"]

    def version(self, restaurant_id):
        """Changes whenever any order of this restaurant is created or updated (used for live refresh)."""
        row = self.db.one(
            "SELECT COUNT(*) AS c, COALESCE(MAX(updated_at), '') AS m FROM orders WHERE restaurant_id = ?",
            (restaurant_id,),
        )
        return f"{row['c']}-{row['m']}"

    def stats(self, restaurant_id, since_utc):
        row = self.db.one(
            "SELECT "
            " (SELECT COUNT(*) FROM orders WHERE restaurant_id = ? AND created_at >= ?) AS orders_today, "
            " (SELECT COUNT(*) FROM orders WHERE restaurant_id = ? AND status = 'Delivered' AND updated_at >= ?) "
            "   AS delivered_today, "
            " (SELECT COALESCE(SUM(total), 0) FROM orders WHERE restaurant_id = ? AND status = 'Delivered' "
            "   AND updated_at >= ?) AS revenue_today, "
            " (SELECT COUNT(*) FROM orders WHERE restaurant_id = ? AND status IN "
            "   ('Accepted', 'Preparing', 'Ready for Pickup', 'Out for Delivery')) AS in_progress",
            (restaurant_id, since_utc) * 3 + (restaurant_id,),
        )
        return dict(row)
