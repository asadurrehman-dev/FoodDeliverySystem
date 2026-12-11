import re
from decimal import Decimal, InvalidOperation

from business.errors import ServiceError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def clean_text(value, label, max_len, required=True):
    text = (value or "").strip()
    if required and not text:
        raise ServiceError(f"{label} is required.")
    if len(text) > max_len:
        raise ServiceError(f"{label} must be at most {max_len} characters.")
    return text


def parse_money(value, label, allow_zero=False, maximum=1_000_000):
    try:
        number = Decimal(str(value).strip().replace(",", ""))
    except (InvalidOperation, AttributeError):
        raise ServiceError(f"{label} must be a number.")
    if not number.is_finite():
        raise ServiceError(f"{label} must be a number.")
    if number < 0 or (number == 0 and not allow_zero):
        raise ServiceError(f"{label} must be greater than zero." if not allow_zero else f"{label} cannot be negative.")
    if number > maximum:
        raise ServiceError(f"{label} is too large.")
    return round(float(number), 2)


def clean_phone(value, required=True):
    phone = (value or "").strip()
    if not phone and not required:
        return ""
    digits = re.sub(r"\D", "", phone)
    if len(digits) < 7 or len(digits) > 15 or not re.fullmatch(r"[+\d\s\-()]+", phone):
        raise ServiceError("Please enter a valid phone number.")
    return phone[:30]
