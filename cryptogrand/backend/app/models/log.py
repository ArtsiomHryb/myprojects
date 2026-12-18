from pydantic import BaseModel


class LogEntry(BaseModel):
    tx_hash: str
    log_index: int
    address: str
    topics: list[str]
    data: str
    event_name: str | None = None
    decoded: bool = False
    args: dict | None = None
    