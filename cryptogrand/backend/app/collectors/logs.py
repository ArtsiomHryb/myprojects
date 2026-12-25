from web3 import Web3
from app.models.log import LogEntry
from app.sources.base import DataSource


def _parse_index(li) -> int:
    if isinstance(li, int):
        return li
    s = str(li).strip()
    return int(s, 16) if s.startswith("0x") else int(s)


async def collect_logs(tx_hash: str, source: DataSource) -> list[LogEntry]:
    raw_logs = await source.get_logs(tx_hash)
    out: list[LogEntry] = []
    for raw in raw_logs:
        try:
            addr = Web3.to_checksum_address(raw["address"])
        except (ValueError, KeyError):
            addr = raw.get("address", "")
        topics = raw.get("topics", []) or []
        out.append(LogEntry(
            tx_hash=raw["transactionHash"].lower(),
            log_index=_parse_index(raw["logIndex"]),
            address=addr,
            topics=topics,
            data=raw.get("data", "0x"),
            event_name=None, decoded=False, args=None,
        ))
    out.sort(key=lambda l: l.log_index)
    return out
