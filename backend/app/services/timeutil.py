"""Time helpers. All times are milliseconds since 1970 (UTC)."""
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from ..config import CAMPUS_TZ

MIN = 60_000
HOUR = 3_600_000
DAY = 86_400_000

_tz = ZoneInfo(CAMPUS_TZ)


def now_ms() -> int:
    return int(time.time() * 1000)


def day_start(ms: int) -> int:
    """Midnight (campus time) of the day that contains `ms`."""
    d = datetime.fromtimestamp(ms / 1000, _tz).replace(hour=0, minute=0, second=0, microsecond=0)
    return int(d.timestamp() * 1000)


def at(day_ms: int, hour: int, minute: int = 0) -> int:
    d = datetime.fromtimestamp(day_ms / 1000, _tz) + timedelta(hours=hour, minutes=minute)
    return int(d.timestamp() * 1000)


def fmt_time(ms: int) -> str:
    # Build the hour by hand: "%-I" (no leading zero) does not work on Windows.
    d = datetime.fromtimestamp(ms / 1000, _tz)
    return f"{d.hour % 12 or 12}:{d.strftime('%M %p')}"


def day_label(ms: int) -> str:
    d, n = day_start(ms), day_start(now_ms())
    if d == n:
        return "Today"
    if d == day_start(n - DAY // 2):
        return "Yesterday"
    dt = datetime.fromtimestamp(ms / 1000, _tz)
    return f"{dt.strftime('%a')} {dt.day} {dt.strftime('%b')}"


def fmt_when(ms: int) -> str:
    return f"{day_label(ms)}, {fmt_time(ms)}"
