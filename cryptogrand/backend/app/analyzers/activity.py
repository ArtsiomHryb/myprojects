from collections import defaultdict
from datetime import date, datetime, timezone

from app.models.activity import ActivityPattern, ActivityPeriod
from app.models.transaction import Transaction


def analyze_activity(txs: list[Transaction]) -> ActivityPattern:
    if not txs:
        return ActivityPattern(
            active_days=0, total_days=0, max_burst_tx_per_day=0,
            max_burst_date=None, quiet_periods=[], pattern="inactive",
        )

    by_day: dict[date, int] = defaultdict(int)
    for tx in txs:
        by_day[tx.block_time.date()] += 1

    days = sorted(by_day.keys())
    total_days = (days[-1] - days[0]).days + 1
    active_days = len(days)

    max_tx = max(by_day.values())
    max_date = max(by_day, key=by_day.get)

    quiet: list[tuple[date, date]] = []
    for i in range(1, len(days)):
        gap = (days[i] - days[i-1]).days
        if gap >= 30:
            quiet.append((days[i-1], days[i]))

    density = active_days / total_days if total_days > 0 else 0
    if density > 0.7:
        pattern = "steady"
    elif max_tx > (sum(by_day.values()) / active_days) * 3:
        pattern = "burst"
    elif active_days < 10:
        pattern = "sparse"
    else:
        pattern = "steady"

    return ActivityPattern(
        active_days=active_days, total_days=total_days,
        max_burst_tx_per_day=max_tx, max_burst_date=max_date,
        quiet_periods=quiet, pattern=pattern,
    )


def analyze_activity_period(txs: list[Transaction]) -> ActivityPeriod:
    if not txs:
        return ActivityPeriod(
            active_period_days=0, days_since_last_tx=None,
            is_currently_active=False,
        )
    first = min(t.block_time for t in txs)
    last = max(t.block_time for t in txs)
    now = datetime.now(timezone.utc)
    days_since = max(0, (now - last).days)
    return ActivityPeriod(
        active_period_days=max(0, (last - first).days),
        days_since_last_tx=days_since,
        is_currently_active=days_since < 30,
    )
