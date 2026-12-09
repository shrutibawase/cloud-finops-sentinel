"""
Business Calendar & Change-Freeze Window Engine
Evaluates whether a given UTC timestamp falls inside active working hours,
weekends, corporate holidays, or deployment freeze windows before allowing auto-shutdown.
Author: Shruti Bawase
"""

from datetime import datetime, date, timezone
from dataclasses import dataclass, field
from typing import List, Set, Tuple, Optional


@dataclass
class FreezeWindow:
    name: str
    start_utc: datetime
    end_utc: datetime
    environments: Set[str] = field(default_factory=lambda: {"dev", "uat", "staging", "prod"})

    def contains(self, ts: datetime, env: str) -> bool:
        if env.lower() not in {e.lower() for e in self.environments}:
            return False
        return self.start_utc <= ts <= self.end_utc


class BusinessCalendar:
    """
    Evaluates operating schedules per environment with timezone offsets and freeze windows.
    """

    def __init__(
        self,
        start_hour_local: int = 8,
        end_hour_local: int = 18,
        utc_offset_hours: float = 0.0,
        holidays: Optional[Set[date]] = None,
        freeze_windows: Optional[List[FreezeWindow]] = None,
    ):
        self.start_hour_local = start_hour_local
        self.end_hour_local = end_hour_local
        self.utc_offset_hours = utc_offset_hours
        self.holidays: Set[date] = set(holidays or set())
        self.freeze_windows: List[FreezeWindow] = list(freeze_windows or [])

    def to_local_hour_and_date(self, ts_utc: datetime) -> Tuple[int, date, int]:
        """Returns (local_hour, local_date, weekday_0_mon_6_sun)."""
        if ts_utc.tzinfo is None:
            ts_utc = ts_utc.replace(tzinfo=timezone.utc)
        total_seconds = ts_utc.timestamp() + (self.utc_offset_hours * 3600)
        local_dt = datetime.fromtimestamp(total_seconds, tz=timezone.utc)
        return local_dt.hour, local_dt.date(), local_dt.weekday()

    def is_business_hours(self, ts_utc: datetime) -> bool:
        hour, local_day, weekday = self.to_local_hour_and_date(ts_utc)
        if weekday >= 5:  # Saturday=5, Sunday=6
            return False
        if local_day in self.holidays:
            return False
        return self.start_hour_local <= hour < self.end_hour_local

    def active_freeze_window(self, ts_utc: datetime, environment: str) -> Optional[str]:
        if ts_utc.tzinfo is None:
            ts_utc = ts_utc.replace(tzinfo=timezone.utc)
        for fw in self.freeze_windows:
            if fw.contains(ts_utc, environment):
                return fw.name
        return None
