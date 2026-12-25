from typing import Literal
from pydantic import BaseModel


class Anomaly(BaseModel):
    type: str
    severity: Literal["low", "medium", "high"]
    rule: str
    evidence_tx_hash: str
    description: str
