"""Timestamps are stored in UTC; these helpers convert for display and for 'today' calculations."""
from datetime import datetime, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None

_FMT = "%Y-%m-%d %H:%M:%S"


def get_tz(name):
    if ZoneInfo is not None:
        try:
            return ZoneInfo(name)
        except Exception:
            pass
    return timezone.utc


def to_local(value, tzname, fmt="%d %b, %I:%M %p"):
    if not value:
        return ""
    moment = datetime.strptime(value, _FMT).replace(tzinfo=timezone.utc)
    return moment.astimezone(get_tz(tzname)).strftime(fmt)


def local_day_start_utc(tzname):
    now = datetime.now(get_tz(tzname))
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return start.astimezone(timezone.utc).strftime(_FMT)
