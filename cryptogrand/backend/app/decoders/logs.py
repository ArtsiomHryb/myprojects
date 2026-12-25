from web3 import Web3
from web3._utils.events import event_abi_to_log_topic

from app.models.contract import ContractInfo
from app.models.log import LogEntry

_w3 = Web3()
_topic_index_cache: dict[str, dict[str, str]] = {}
_contract_obj_cache: dict[str, object] = {}


def _build_topic_index(abi: list[dict]) -> dict[str, str]:
    idx: dict[str, str] = {}
    for item in abi:
        if item.get("type") != "event":
            continue
        topic_hex = "0x" + event_abi_to_log_topic(item).hex()
        idx[topic_hex.lower()] = item["name"]
    return idx


def _get_topic_index(contract: ContractInfo) -> dict[str, str]:
    key = contract.address.lower()
    if key not in _topic_index_cache:
        _topic_index_cache[key] = _build_topic_index(contract.abi or [])
    return _topic_index_cache[key]


def _get_contract_obj(contract: ContractInfo):
    key = contract.address.lower()
    if key not in _contract_obj_cache:
        _contract_obj_cache[key] = _w3.eth.contract(
            address=contract.address, abi=contract.abi,
        )
    return _contract_obj_cache[key]


def _serialize_arg(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, bytes):
        return "0x" + v.hex()
    if isinstance(v, int):
        return str(v)
    if isinstance(v, (list, tuple)):
        return [_serialize_arg(x) for x in v]
    if isinstance(v, dict):
        return {k: _serialize_arg(x) for k, x in v.items()}
    return str(v)


def decode_logs(
    logs: list[LogEntry], contracts: dict[str, ContractInfo],
) -> list[LogEntry]:
    for log in logs:
        if not log.topics:
            log.decoded = False
            continue
        contract = contracts.get(log.address)
        if not contract or not contract.abi:
            log.decoded = False
            continue
        idx = _get_topic_index(contract)
        name = idx.get(log.topics[0].lower())
        if not name:
            log.decoded = False
            continue
        try:
            c = _get_contract_obj(contract)
            event_factory = getattr(c.events, name)()
            decoded = event_factory.process_log(
                {"topics": log.topics, "data": log.data}
            )
            log.event_name = decoded.event
            log.args = {k: _serialize_arg(v) for k, v in decoded.args.items()}
            log.decoded = True
        except Exception:
            log.decoded = False
    return logs
