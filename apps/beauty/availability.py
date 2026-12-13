"""Public availability calendar. Shows only a status per date; never times, names or notes."""

import calendar
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from django.utils import timezone

from .models import Reservation

AVAILABLE = "available"  # "Available to enquire"
LIMITED = "limited"  # some times taken
UNAVAILABLE = "unavailable"  # fully blocked or booked
PAST = "past"
OUTSIDE = "outside"  # padding days from neighbouring months

HORIZON_DAYS = 365


@dataclass(frozen=True)
class Day:
    date: date
    status: str


def _local_midnight(d: date) -> datetime:
    return timezone.make_aware(datetime.combine(d, time.min), timezone.get_default_timezone())


def day_statuses(artist, start: date, end: date, today: date) -> dict[date, str]:
    """Status for each date in [start, end)."""
    window_start, window_end = _local_midnight(start), _local_midnight(end)
    ranges = list(
        Reservation.objects.filter(
            artist=artist, is_active=True, during__overlap=(window_start, window_end))
        .values_list("during", flat=True)
    )
    statuses = {}
    d = start
    while d < end:
        if d <= today or d > today + timedelta(days=HORIZON_DAYS):
            statuses[d] = PAST
        else:
            day_start, day_end = _local_midnight(d), _local_midnight(d + timedelta(days=1))
            pieces = sorted(
                (max(r.lower, day_start), min(r.upper, day_end))
                for r in ranges if r.lower < day_end and r.upper > day_start
            )
            if not pieces:
                statuses[d] = AVAILABLE
            else:
                covered_to = day_start
                for lower, upper in pieces:
                    if lower > covered_to:
                        break
                    covered_to = max(covered_to, upper)
                statuses[d] = UNAVAILABLE if covered_to >= day_end else LIMITED
        d += timedelta(days=1)
    return statuses


def month_grid(artist, year: int, month: int, today: date | None = None) -> list[list[Day]]:
    """Weeks (Saturday first, as is common in Bangladesh) of Day objects for one month."""
    today = today or timezone.localdate()
    cal = calendar.Calendar(firstweekday=calendar.SATURDAY)
    weeks = cal.monthdatescalendar(year, month)
    start, end = weeks[0][0], weeks[-1][-1] + timedelta(days=1)
    statuses = day_statuses(artist, start, end, today) if artist else {}
    return [
        [Day(d, OUTSIDE if d.month != month else statuses.get(d, PAST)) for d in week]
        for week in weeks
    ]
