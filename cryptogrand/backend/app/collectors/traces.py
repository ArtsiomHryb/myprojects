from web3 import Web3
from app.models.trace import Trace
from app.sources.base import DataSource


async def collect_traces(tx_hash: str, source: DataSource) -> list[Trace]:
    flat = await source.get_internal_traces(tx_hash)
    return build_trace_tree(flat)


def build_trace_tree(flat: list[dict]) -> list[Trace]:
    by_id: dict[str, Trace] = {}
    for t in flat:
        trace_id = t["traceId"]
        depth = len(trace_id.split("_")) - 1
        inp = t.get("input") or ""
        selector = inp[:10] if inp.startswith("0x") and len(inp) >= 10 else None

        raw_type = (t.get("callType") or t.get("type") or "call").lower()
        mapping = {
            "call": "CALL", "delegatecall": "DELEGATECALL",
            "staticcall": "STATICCALL", "create": "CREATE",
            "create2": "CREATE2", "suicide": "SELFDESTRUCT",
        }
        try:
            from_cs = Web3.to_checksum_address(t["from"])
        except (ValueError, KeyError, TypeError):
            continue

        raw_to = t.get("to")
        if raw_to:
            try:
                to_cs = Web3.to_checksum_address(raw_to)
            except (ValueError, TypeError):
                continue
        else:
            to_cs = ""

        by_id[trace_id] = Trace(
            tx_hash=t["hash"],
            trace_id=trace_id, depth=depth,
            from_addr=from_cs, to_addr=to_cs,
            call_type=mapping.get(raw_type, "CALL"),
            value_wei=t.get("value", "0"),
            gas=int(t.get("gas", 0) or 0),
            error=t.get("errCode") or None,
            input_selector=selector,
            children=[],
        )

    roots: list[Trace] = []
    for trace_id, node in by_id.items():
        parts = trace_id.split("_")
        if len(parts) == 1:
            roots.append(node)
        else:
            parent = by_id.get("_".join(parts[:-1]))
            if parent is not None:
                parent.children.append(node)
            else:
                roots.append(node)

    def _sort(node: Trace) -> None:
        node.children.sort(key=lambda c: c.trace_id)
        for c in node.children:
            _sort(c)

    for r in roots:
        _sort(r)
    roots.sort(key=lambda r: r.trace_id)
    return roots
