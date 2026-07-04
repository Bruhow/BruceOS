from datetime import datetime, timezone
from zoneinfo import ZoneInfo


DEFAULT_LOCAL_TIMEZONE = "America/Chicago"


def milliseconds_to_utc(value: object) -> str:
    """Convert a millisecond Unix timestamp to a readable UTC string."""
    dt = _milliseconds_to_datetime(value, timezone.utc)
    if dt is None:
        return "-"
    return dt.strftime("%Y-%m-%d %H:%M:%S %Z")


def milliseconds_to_local(value: object, tz_name: str = DEFAULT_LOCAL_TIMEZONE) -> str:
    """Convert a millisecond Unix timestamp to a readable local time string."""
    local_zone = ZoneInfo(tz_name)
    dt = _milliseconds_to_datetime(value, local_zone)
    if dt is None:
        return "-"
    return dt.strftime("%Y-%m-%d %H:%M:%S %Z")


def _milliseconds_to_datetime(value: object, tz: timezone | ZoneInfo) -> datetime | None:
    try:
        milliseconds = int(str(value))
    except (TypeError, ValueError):
        return None

    return datetime.fromtimestamp(milliseconds / 1000, tz=tz)
