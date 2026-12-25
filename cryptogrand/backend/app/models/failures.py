from pydantic import BaseModel


class FailedTxSummary(BaseModel):
    count: int
    total_fee_wei: str
    recent_hashes: list[str]
    common_revert_reasons: list[str]
