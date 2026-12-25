from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
from web3 import Web3

from app.models.transaction import Transaction
from app.models.transfer import Transfer
from app.sources.base import DataSource


def _direction(wallet: str, from_addr: str, to_addr: str) -> str:
    w = wallet.lower()
    f, t = from_addr.lower(), to_addr.lower()
    if f == t == w:
        return "self"
    if f == w:
        return "out"
    if t == w:
        return "in"
    return "out"


async def collect_transactions(address: str, source: DataSource) -> list[Transaction]:
    checksum = Web3.to_checksum_address(address)
    native_txs = await source.get_native_txs(checksum)
    token_transfers = await source.get_token_transfers(checksum)

    transfers_by_tx: dict[str, list[dict]] = defaultdict(list)
    for tt in token_transfers:
        transfers_by_tx[tt["hash"].lower()].append(tt)

    out: list[Transaction] = []
    for raw in native_txs:
        tx_hash = raw["hash"].lower()
        block_time = datetime.fromtimestamp(int(raw["timeStamp"]), tz=timezone.utc)
        gas_used = int(raw["gasUsed"])
        gas_price = int(raw["gasPrice"])
        fee_wei = str(gas_used * gas_price)
        status = "success" if raw.get("isError", "0") == "0" else "failed"
        from_cs = Web3.to_checksum_address(raw["from"])
        to_cs = Web3.to_checksum_address(raw["to"]) if raw.get("to") else None
        wallet_paid = raw["from"].lower() == checksum.lower()

        tx_transfers: list[Transfer] = []

        if status == "success" and int(raw.get("value", "0")) > 0 and to_cs:
            tx_transfers.append(Transfer(
                transfer_id=f"{tx_hash}:native",
                tx_hash=tx_hash, block_number=int(raw["blockNumber"]),
                block_time=block_time,
                from_addr=from_cs, to_addr=to_cs,
                direction=_direction(checksum, from_cs, to_cs),
                asset_type="native", asset_symbol="ETH", asset_address=None,
                amount_raw=raw["value"],
                amount=Decimal(raw["value"]) / Decimal(10**18),
                decimals=18,
                fee_wei=fee_wei if wallet_paid else None,
                fee_paid_by_target=wallet_paid,
                gas_used=gas_used, gas_price_wei=str(gas_price),
                tx_status=status,
                is_contract_call=bool(raw.get("input", "0x") != "0x"),
            ))

        for tt in transfers_by_tx.get(tx_hash, []):
            decimals = int(tt.get("tokenDecimal", 18))
            tt_from = Web3.to_checksum_address(tt["from"])
            tt_to = Web3.to_checksum_address(tt["to"])
            tx_transfers.append(Transfer(
                transfer_id=f"{tx_hash}:{tt.get('logIndex', '0')}",
                tx_hash=tx_hash, block_number=int(tt["blockNumber"]),
                block_time=block_time,
                from_addr=tt_from, to_addr=tt_to,
                direction=_direction(checksum, tt_from, tt_to),
                asset_type="erc20",
                asset_symbol=tt.get("tokenSymbol"),
                asset_address=Web3.to_checksum_address(tt["contractAddress"]),
                amount_raw=tt["value"],
                amount=Decimal(tt["value"]) / Decimal(10**decimals),
                decimals=decimals,
                fee_wei=fee_wei if wallet_paid else None,
                fee_paid_by_target=wallet_paid,
                gas_used=gas_used, gas_price_wei=str(gas_price),
                tx_status=status,
                is_contract_call=True,
            ))

        dirs = {t.direction for t in tx_transfers}
        if len(dirs) > 1:
            tx_direction = "mixed"
        elif dirs == {"self"}:
            tx_direction = "self"
        elif dirs:
            tx_direction = next(iter(dirs))
        else:
            tx_direction = "self"

        inp = raw.get("input", "0x") or "0x"
        is_call = inp != "0x" and len(inp) > 2
        is_creation = to_cs is None and is_call
        input_hash = hashlib.sha256(inp.encode()).hexdigest() if inp != "0x" else ""

        out.append(Transaction(
            tx_hash=tx_hash,
            block_number=int(raw["blockNumber"]),
            block_time=block_time,
            from_addr=from_cs, to_addr=to_cs,
            value_wei=raw["value"],
            input=inp if not is_creation else inp[:102],
            input_preview=inp[:102],
            input_hash=input_hash,
            gas_used=gas_used, gas_price_wei=str(gas_price), fee_wei=fee_wei,
            status=status, is_contract_call=is_call,
            is_contract_creation=is_creation,
            method=None, transfers=tx_transfers,
            direction=tx_direction,
        ))

    return out
