from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field
from app.models.transfer import Transfer


class MethodInfo(BaseModel):
    selector: str
    name: str | None
    decoded: bool
    args: dict | None


class Transaction(BaseModel):
    tx_hash: str
    block_number: int
    block_time: datetime
    from_addr: str
    to_addr: str | None
    value_wei: str
    input: str
    input_preview: str = ""
    input_hash: str = ""
    gas_used: int
    gas_price_wei: str
    fee_wei: str
    status: Literal["success", "failed"]
    is_contract_call: bool
    is_contract_creation: bool = False
    method: MethodInfo | None = None
    transfers: list[Transfer] = Field(default_factory=list)
    direction: Literal["in", "out", "mixed", "self"]
    