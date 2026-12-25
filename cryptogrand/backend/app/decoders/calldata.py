from decimal import Decimal
from typing import Any
from web3 import Web3

from app.decoders.abi_registry import lookup_selector
from app.models.transaction import MethodInfo

_w3 = Web3()
_abi_id_cache: dict[int, object] = {}


def _serialize(v: Any) -> Any:
    if isinstance(v, bool):
        return v
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, bytes):
        return "0x" + v.hex()
    if isinstance(v, int):
        return str(v)
    if isinstance(v, (list, tuple)):
        return [_serialize(x) for x in v]
    if isinstance(v, dict):
        return {k: _serialize(x) for k, x in v.items()}
    return v


def _get_contract(abi: list[dict]):
    key = id(abi)
    if key not in _abi_id_cache:
        _abi_id_cache[key] = _w3.eth.contract(abi=abi)
    return _abi_id_cache[key]


async def decode_calldata(input_hex: str, abi: list[dict] | None) -> MethodInfo:
    selector = (
        input_hex[:10]
        if input_hex and input_hex.startswith("0x") and len(input_hex) >= 10
        else ""
    )
    if not abi:
        name = await lookup_selector(selector) if selector else None
        return MethodInfo(selector=selector, name=name, decoded=False, args=None)
    try:
        contract = _get_contract(abi)
        func, args = contract.decode_function_input(input_hex)
        return MethodInfo(
            selector=selector, name=func.fn_name, decoded=True,
            args={k: _serialize(v) for k, v in args.items()},
        )
    except Exception:
        name = await lookup_selector(selector) if selector else None
        return MethodInfo(selector=selector, name=name, decoded=False, args=None)
