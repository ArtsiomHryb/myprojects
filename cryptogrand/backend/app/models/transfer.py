from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel


class Transfer(BaseModel):
    transfer_id: str
    tx_hash: str
    block_number: int
    block_time: datetime
    from_addr: str
    to_addr: str
    direction: Literal["in", "out", "self"]
    asset_type: Literal["native", "erc20", "erc721", "erc1155"]
    asset_symbol: str | None
    asset_address: str | None
    amount_raw: str
    amount: Decimal
    decimals: int
    fee_wei: str | None
    fee_paid_by_target: bool
    gas_used: int
    gas_price_wei: str
    tx_status: Literal["success", "failed"]
    is_contract_call: bool
