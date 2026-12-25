from pydantic import BaseModel


class ContractInfo(BaseModel):
    address: str
    abi: list[dict] | None
    verified: bool
    source_url: str | None
    source_code_available: bool
