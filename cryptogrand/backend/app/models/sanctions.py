from datetime import datetime
from pydantic import BaseModel


class SanctionsMatch(BaseModel):
    address: str
    list_source: str
    first_interaction: datetime
    last_interaction: datetime
    total_volume: str
    asset: str
    tx_count: int


class SanctionsAnalysis(BaseModel):
    matches: list[SanctionsMatch]
    total_matches: int
    high_risk_tx_hashes: list[str]
