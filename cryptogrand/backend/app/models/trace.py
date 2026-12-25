from typing import Literal
from pydantic import BaseModel


class Trace(BaseModel):
    tx_hash: str
    trace_id: str
    depth: int
    from_addr: str
    to_addr: str
    call_type: Literal["CALL", "DELEGATECALL", "STATICCALL", "CREATE", "CREATE2", "SELFDESTRUCT"]
    value_wei: str
    gas: int
    error: str | None = None
    input_selector: str | None = None
    children: list["Trace"] = []


Trace.model_rebuild()
