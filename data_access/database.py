"""SQLite connection, schema and transaction helper (Data Access Layer)."""
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS restaurants (
    restaurant_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    address       TEXT NOT NULL DEFAULT '',
    phone         TEXT NOT NULL DEFAULT '',
    delivery_fee  REAL NOT NULL DEFAULT 0 CHECK (delivery_fee >= 0),
    min_order     REAL NOT NULL DEFAULT 0 CHECK (min_order >= 0),
    is_open       INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('customer', 'admin', 'rider')),
    phone         TEXT NOT NULL DEFAULT '',
    address       TEXT NOT NULL DEFAULT '',
    restaurant_id INTEGER REFERENCES restaurants(restaurant_id) ON DELETE SET NULL,
    is_active     INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS menu_items (
    item_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(restaurant_id) ON DELETE CASCADE,
    name          TEXT NOT NULL,
    description   TEXT NOT NULL DEFAULT '',
    category      TEXT NOT NULL DEFAULT 'General',
    price         REAL NOT NULL CHECK (price >= 0),
    available     INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS orders (
    order_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id      INTEGER NOT NULL REFERENCES users(user_id),
    restaurant_id    INTEGER NOT NULL REFERENCES restaurants(restaurant_id),
    subtotal         REAL NOT NULL,
    delivery_fee     REAL NOT NULL,
    total            REAL NOT NULL,
    status           TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN (
        'Pending', 'Accepted', 'Preparing', 'Ready for Pickup',
        'Out for Delivery', 'Delivered', 'Rejected', 'Cancelled')),
    delivery_address TEXT NOT NULL,
    phone            TEXT NOT NULL,
    notes            TEXT NOT NULL DEFAULT '',
    created_at       TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at       TEXT NOT NULL DEFAULT (datetime('now'))
);

-- item_name and price are copied at order time, so later menu edits never change history.
CREATE TABLE IF NOT EXISTS order_items (
    order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id      INTEGER NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    item_id       INTEGER REFERENCES menu_items(item_id) ON DELETE SET NULL,
    item_name     TEXT NOT NULL,
    quantity      INTEGER NOT NULL CHECK (quantity > 0),
    price         REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS deliveries (
    delivery_id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id    INTEGER NOT NULL UNIQUE REFERENCES orders(order_id) ON DELETE CASCADE,
    rider_id    INTEGER REFERENCES users(user_id),
    status      TEXT NOT NULL DEFAULT 'Unassigned' CHECK (status IN (
        'Unassigned', 'Assigned', 'Out for Delivery', 'Delivered', 'Cancelled')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS payments (
    payment_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id       INTEGER NOT NULL UNIQUE REFERENCES orders(order_id) ON DELETE CASCADE,
    amount         REAL NOT NULL,
    payment_method TEXT NOT NULL DEFAULT 'Cash on Delivery',
    status         TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending', 'Paid', 'Cancelled')),
    paid_at        TEXT
);

CREATE INDEX IF NOT EXISTS idx_orders_customer   ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_restaurant ON orders(restaurant_id, status);
CREATE INDEX IF NOT EXISTS idx_items_restaurant  ON menu_items(restaurant_id);
CREATE INDEX IF NOT EXISTS idx_deliveries_rider  ON deliveries(rider_id, status);
"""


class Database:
    """One SQLite connection (lazily opened) with a nestable transaction context manager."""

    def __init__(self, path):
        self.path = str(path)
        self._conn = None
        self._depth = 0

    @property
    def conn(self):
        if self._conn is None:
            conn = sqlite3.connect(self.path, isolation_level=None, timeout=10)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA journal_mode = WAL")
            self._conn = conn
        return self._conn

    def execute(self, sql, params=()):
        return self.conn.execute(sql, params)

    def one(self, sql, params=()):
        return self.execute(sql, params).fetchone()

    def all(self, sql, params=()):
        return self.execute(sql, params).fetchall()

    @contextmanager
    def tx(self):
        """All-or-nothing block. BEGIN IMMEDIATE takes the write lock up front so two
        simultaneous writers cannot interleave (e.g. two riders accepting the same order)."""
        outermost = self._depth == 0
        if outermost:
            self.conn.execute("BEGIN IMMEDIATE")
        self._depth += 1
        try:
            yield
        except BaseException:
            self._depth -= 1
            if outermost:
                self.conn.execute("ROLLBACK")
            raise
        else:
            self._depth -= 1
            if outermost:
                self.conn.execute("COMMIT")

    def init_schema(self):
        self.conn.executescript(SCHEMA)

    def close(self):
        if self._conn is not None:
            self._conn.close()
            self._conn = None
