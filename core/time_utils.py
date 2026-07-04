from datetime import date, datetime, time, timezone
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


DEFAULT_LOCAL_TIMEZONE = "America/Chicago"


def milliseconds_to_utc(value: object) -> str:
    """Convert a millisecond Unix timestamp to a readable UTC string."""
    dt = _milliseconds_to_datetime(value, timezone.utc)
    if dt is None:
        return "-"
    return dt.strftime("%Y-%m-%d %H:%M:%S %Z")


def milliseconds_to_local(value: object, tz_name: str = DEFAULT_LOCAL_TIMEZONE) -> str:
    """Convert a millisecond Unix timestamp to a readable local time string."""
    utc_dt = _milliseconds_to_datetime(value, timezone.utc)
    if utc_dt is None:
        return "-"
    local_dt = _to_local_datetime(utc_dt, tz_name)
    return _format_local(local_dt, tz_name)


def _milliseconds_to_datetime(value: object, tz: timezone | ZoneInfo) -> datetime | None:
    milliseconds = _milliseconds_to_int(value)
    if milliseconds is None:
        return None

    return datetime.fromtimestamp(milliseconds / 1000, tz=tz)


def timestamp_to_datetimes(value: Any, local_timezone: str = DEFAULT_LOCAL_TIMEZONE) -> tuple[int | None, str, str]:
    milliseconds = _milliseconds_to_int(value)
    if milliseconds is None:
        return None, "-", "-"

    utc_dt = datetime.fromtimestamp(milliseconds / 1000, tz=timezone.utc)
    local_dt = _to_local_datetime(utc_dt, local_timezone)

    return (
        milliseconds,
        utc_dt.strftime("%Y-%m-%d %H:%M:%S UTC"),
        _format_local(local_dt, local_timezone),
    )


def today_local(tz_name: str = DEFAULT_LOCAL_TIMEZONE) -> date:
    return datetime.now(_timezone(tz_name)).date()


def local_day_bounds_ms(day: date, tz_name: str = DEFAULT_LOCAL_TIMEZONE) -> tuple[int, int]:
    local_zone = _timezone(tz_name)
    start_local = datetime.combine(day, time.min, tzinfo=local_zone)
    end_local = datetime.combine(day, time.max, tzinfo=local_zone)
    return (
        int(start_local.astimezone(timezone.utc).timestamp() * 1000),
        int(end_local.astimezone(timezone.utc).timestamp() * 1000),
    )


def _milliseconds_to_int(value: object) -> int | None:
    try:
        return int(float(str(value)))
    except (OSError, OverflowError, TypeError, ValueError):
        return None


def _to_local_datetime(utc_dt: datetime, tz_name: str) -> datetime:
    return utc_dt.astimezone(_timezone(tz_name))


def _timezone(tz_name: str) -> ZoneInfo:
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        return ZoneInfo(DEFAULT_LOCAL_TIMEZONE)


def _format_local(dt: datetime, tz_name: str) -> str:
    return f"{dt.strftime('%Y-%m-%d %H:%M:%S')} {tz_name} ({dt.strftime('%Z')})"
