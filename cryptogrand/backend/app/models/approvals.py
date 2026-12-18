from datetime import datetime
from pydantic import BaseModel


class ApprovalEvent(BaseModel):
    token_symbol: str | None = None
    token_address: str
    spender: str
    spender_label: str | None = None
    spender_category: str = "unknown"
    amount: str
    is_unlimited: bool
    tx_hash: str
    block_time: datetime
    active: bool


class ApprovalAnalysis(BaseModel):
    approvals: list[ApprovalEvent]
    unlimited_count: int
    unique_spenders: int
    unique_tokens: int
    