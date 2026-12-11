from models._base import build
from models.menu_item import MenuItem


def _like(text):
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


class MenuRepository:
    def __init__(self, db):
        self.db = db

    def list_for_restaurant(self, restaurant_id, query=None):
        sql = "SELECT * FROM menu_items WHERE restaurant_id = ?"
        params = [restaurant_id]
        if query:
            sql += (" AND (name LIKE ? ESCAPE '\\' OR description LIKE ? ESCAPE '\\'"
                    " OR category LIKE ? ESCAPE '\\')")
            params += [_like(query)] * 3
        sql += " ORDER BY category COLLATE NOCASE, name COLLATE NOCASE"
        return [build(MenuItem, r) for r in self.db.all(sql, params)]

    def get(self, item_id):
        return build(MenuItem, self.db.one("SELECT * FROM menu_items WHERE item_id = ?", (item_id,)))

    def get_many(self, item_ids):
        ids = list(item_ids)
        if not ids:
            return []
        marks = ",".join("?" * len(ids))
        rows = self.db.all(f"SELECT * FROM menu_items WHERE item_id IN ({marks})", ids)
        return [build(MenuItem, r) for r in rows]

    def create(self, restaurant_id, name, description, category, price):
        cur = self.db.execute(
            "INSERT INTO menu_items (restaurant_id, name, description, category, price) VALUES (?, ?, ?, ?, ?)",
            (restaurant_id, name, description, category, price),
        )
        return cur.lastrowid

    def update(self, item_id, name, description, category, price):
        self.db.execute(
            "UPDATE menu_items SET name = ?, description = ?, category = ?, price = ? WHERE item_id = ?",
            (name, description, category, price, item_id),
        )

    def set_available(self, item_id, available):
        self.db.execute("UPDATE menu_items SET available = ? WHERE item_id = ?", (1 if available else 0, item_id))

    def delete(self, item_id):
        self.db.execute("DELETE FROM menu_items WHERE item_id = ?", (item_id,))
