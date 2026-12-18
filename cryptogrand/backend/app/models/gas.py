from pydantic import BaseModel


class GasAnalysis(BaseModel):
    total_paid_wei: str
    avg_gas_price_gwei: float
    median_gas_price_gwei: float
    overpaid_wei: str
    most_expensive_tx: str | None
    most_expensive_fee_wei: str | None
    tx_count: int
    