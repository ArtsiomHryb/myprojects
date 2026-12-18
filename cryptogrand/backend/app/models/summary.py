from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel
from app.models.statistics import CounterpartyStat


class SummaryCounts(BaseModel):
    total_transfers: int
    incoming: int
    outgoing: int
    self: int
    unique_tx: int
    unique_counterparties: int
    unique_assets: int


class FeeSummary(BaseModel):
    total_wei: str


class AssetSummary(BaseModel):
    symbol: str
    address: str | None
    decimals: int
    tx_count: int
    volume: Decimal


class ContractStats(BaseModel):
    total: int
    verified: int
    unverified: int


class Summary(BaseModel):
    address: str
    chain: str
    label: str | None = None
    category: str = "unknown"
    first_tx: datetime | None
    last_tx: datetime | None
    counts: SummaryCounts
    fees: FeeSummary
    assets: list[AssetSummary]
    top_counterparties: list[CounterpartyStat]
    risk_score: float
    anomaly_counts: dict[str, int]
    contract_stats: ContractStats
    active_period_days: int
    days_since_last_tx: int | None
    is_currently_active: bool
    