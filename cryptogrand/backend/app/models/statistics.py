from datetime import date
from decimal import Decimal
from pydantic import BaseModel


class TimelineBucket(BaseModel):
    date: date
    tx_count: int
    volume_by_asset: dict[str, Decimal]


class AssetShare(BaseModel):
    symbol: str
    address: str | None
    tx_count: int
    volume: Decimal
    share: float


class MonthBucket(BaseModel):
    month: str
    in_count: int
    out_count: int
    in_volume: Decimal
    out_volume: Decimal


class CounterpartyStat(BaseModel):
    address: str
    label: str | None = None
    category: str = "unknown"
    tx_count: int
    volume: Decimal


class FeeBucket(BaseModel):
    date: date
    total_fee_wei: str
    tx_count: int


class HeatmapCell(BaseModel):
    weekday: int
    hour: int
    count: int


class Statistics(BaseModel):
    activity_timeline: list[TimelineBucket]
    asset_distribution: list[AssetShare]
    in_out_by_month: list[MonthBucket]
    top_counterparties: list[CounterpartyStat]
    fees_by_day: list[FeeBucket]
    activity_heatmap: list[HeatmapCell]
    