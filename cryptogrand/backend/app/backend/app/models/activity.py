from datetime import date
from pydantic import BaseModel


class ActivityPattern(BaseModel):
    active_days: int
    total_days: int
    max_burst_tx_per_day: int
    max_burst_date: date | None
    quiet_periods: list[tuple[date, date]]
    pattern: str


class ActivityPeriod(BaseModel):
    active_period_days: int
    days_since_last_tx: int | None
    is_currently_active: bool
    