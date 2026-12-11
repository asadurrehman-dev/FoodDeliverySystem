import hashlib
import hmac
import secrets
import sqlite3

from business.errors import ServiceError
from business.validation import EMAIL_RE, clean_phone, clean_text
from models.user import ROLE_ADMIN, ROLE_CUSTOMER, ROLE_RIDER

MIN_PASSWORD_LENGTH = 8


def generate_password_hash(password: str) -> str:
    """Generate a salted PBKDF2-SHA256 password hash using standard library."""
    salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"pbkdf2:sha256:100000${salt}${key.hex()}"


def check_password_hash(pwhash: str, password: str) -> bool:
    """Verify password against hashed value."""
    if not pwhash or not password:
        return False
    try:
        if pwhash.startswith("pbkdf2:sha256:"):
            parts = pwhash.split("$")
            if len(parts) == 3:
                rounds = int(parts[0].split(":")[2])
                salt = parts[1]
                expected_key = parts[2]
                computed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), rounds)
                return hmac.compare_digest(computed.hex(), expected_key)
        return False
    except Exception:
        return False


# Checked when the email is unknown so that login takes the same time either way.
_DUMMY_HASH = generate_password_hash("not-a-real-password")


class AuthService:
    def __init__(self, users):
        self.users = users

    # ---- validation ---------------------------------------------------
    @staticmethod
    def _check_password(password):
        if not password or len(password) < MIN_PASSWORD_LENGTH:
            raise ServiceError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
        if len(password) > 128:
            raise ServiceError("Password is too long.")

    def _create(self, role, name, email, password, phone="", address="", restaurant_id=None):
        name = clean_text(name, "Name", 80)
        email = clean_text(email, "Email", 120).lower()
        if not EMAIL_RE.match(email):
            raise ServiceError("Please enter a valid email address.")
        self._check_password(password)
        phone = clean_phone(phone, required=False)
        address = clean_text(address, "Address", 300, required=False)
        if self.users.get_by_email(email):
            raise ServiceError("An account with this email already exists.")
        try:
            user_id = self.users.create(
                name, email, generate_password_hash(password), role, phone, address, restaurant_id
            )
        except sqlite3.IntegrityError:
            raise ServiceError("An account with this email already exists.")
        return self.users.get(user_id)

    # ---- use cases ----------------------------------------------------
    def register_customer(self, name, email, password, phone="", address=""):
        return self._create(ROLE_CUSTOMER, name, email, password, phone, address)

    def create_rider(self, name, email, password, phone=""):
        return self._create(ROLE_RIDER, name, email, password, phone)

    def create_admin(self, name, email, password, restaurant_id):
        return self._create(ROLE_ADMIN, name, email, password, restaurant_id=restaurant_id)

    def login(self, email, password):
        user = self.users.get_by_email((email or "").strip().lower())
        valid = check_password_hash(user.password_hash if user else _DUMMY_HASH, password or "")
        if not user or not valid or not user.is_active:
            raise ServiceError("Invalid email or password.")
        return user

    def get_user(self, user_id):
        """Return the user only if the account still exists and is active."""
        user = self.users.get(user_id)
        return user if user and user.is_active else None

    def set_password(self, email, new_password):
        user = self.users.get_by_email((email or "").strip().lower())
        if not user:
            raise ServiceError("No account with that email.")
        self._check_password(new_password)
        self.users.set_password_hash(user.user_id, generate_password_hash(new_password))

    def remember_contact(self, user, phone, address):
        self.users.update_contact(user.user_id, phone, address)

    def list_riders(self):
        return self.users.list_by_role(ROLE_RIDER)

    def set_rider_active(self, rider_id, active):
        rider = self.users.get(rider_id)
        if not rider or rider.role != ROLE_RIDER:
            raise ServiceError("Rider not found.")
        self.users.set_active(rider_id, active)
