from models._base import build
from models.user import User


class UserRepository:
    def __init__(self, db):
        self.db = db

    def create(self, name, email, password_hash, role, phone="", address="", restaurant_id=None):
        cur = self.db.execute(
            "INSERT INTO users (name, email, password_hash, role, phone, address, restaurant_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (name, email, password_hash, role, phone, address, restaurant_id),
        )
        return cur.lastrowid

    def get(self, user_id):
        return build(User, self.db.one("SELECT * FROM users WHERE user_id = ?", (user_id,)))

    def get_by_email(self, email):
        return build(User, self.db.one("SELECT * FROM users WHERE email = ?", (email,)))

    def list_by_role(self, role):
        rows = self.db.all("SELECT * FROM users WHERE role = ? ORDER BY name", (role,))
        return [build(User, r) for r in rows]

    def set_active(self, user_id, active):
        self.db.execute("UPDATE users SET is_active = ? WHERE user_id = ?", (1 if active else 0, user_id))

    def update_contact(self, user_id, phone, address):
        self.db.execute("UPDATE users SET phone = ?, address = ? WHERE user_id = ?", (phone, address, user_id))

    def set_password_hash(self, user_id, password_hash):
        self.db.execute("UPDATE users SET password_hash = ? WHERE user_id = ?", (password_hash, user_id))
