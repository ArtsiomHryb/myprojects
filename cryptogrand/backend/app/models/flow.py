from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel


class FlowNode(BaseModel):
    id: str
    label: str
    category: str
    volume: Decimal
    tx_count: int
    in_count: int = 0
    out_count: int = 0
    first_seen: datetime | None = None
    last_seen: datetime | None = None


class FlowEdge(BaseModel):
    source: str
    target: str
    asset: str
    amount: Decimal
    tx_hashes: list[str]


class FlowGraph(BaseModel):
    nodes: list[FlowNode]
    edges: list[FlowEdge]
