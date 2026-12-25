from collections import defaultdict
from datetime import datetime
from decimal import Decimal

from app.config import get_settings
from app.models.flow import FlowGraph, FlowNode, FlowEdge
from app.models.transaction import Transaction


def build_flow_graph(txs: list[Transaction], address: str) -> FlowGraph:
    settings = get_settings()
    max_nodes = settings.max_flow_nodes

    volumes: dict[str, Decimal] = defaultdict(lambda: Decimal(0))
    tx_counts: dict[str, int] = defaultdict(int)
    in_counts: dict[str, int] = defaultdict(int)
    out_counts: dict[str, int] = defaultdict(int)
    first_seen: dict[str, datetime] = {}
    last_seen: dict[str, datetime] = {}

    for tx in txs:
        for tr in tx.transfers:
            if tr.tx_status != "success":
                continue
            if tr.direction == "self":
                continue
            cp = tr.to_addr if tr.direction == "out" else tr.from_addr
            volumes[cp] += tr.amount
            tx_counts[cp] += 1
            if tr.direction == "out":
                out_counts[cp] += 1
            else:
                in_counts[cp] += 1
            t = tx.block_time
            first_seen[cp] = min(first_seen[cp], t) if cp in first_seen else t
            last_seen[cp] = max(last_seen[cp], t) if cp in last_seen else t

    sorted_cp = sorted(volumes.items(), key=lambda x: -x[1])

    target_in = sum(1 for tx in txs for tr in tx.transfers
                    if tr.tx_status == "success" and tr.direction == "in")
    target_out = sum(1 for tx in txs for tr in tx.transfers
                     if tr.tx_status == "success" and tr.direction == "out")

    nodes: list[FlowNode] = [
        FlowNode(
            id=address, label=address[:10] + "…", category="target",
            volume=Decimal(0), tx_count=len(txs),
            in_count=target_in, out_count=target_out,
        )
    ]

    kept = 0
    for cp, vol in sorted_cp:
        if kept >= max_nodes:
            break
        if cp.lower() == address.lower():
            continue
        nodes.append(FlowNode(
            id=cp, label=cp[:10] + "…", category="unknown",
            volume=vol, tx_count=tx_counts[cp],
            in_count=in_counts[cp], out_count=out_counts[cp],
            first_seen=first_seen.get(cp), last_seen=last_seen.get(cp),
        ))
        kept += 1

    rest = [(cp, v) for cp, v in sorted_cp[kept:] if cp.lower() != address.lower()]
    if rest:
        nodes.append(FlowNode(
            id="__other__",
            label=f"Other ({len(rest)} addresses)",
            category="aggregated",
            volume=sum((v for _, v in rest), Decimal(0)),
            tx_count=sum(tx_counts[cp] for cp, _ in rest),
        ))

    node_ids = {n.id for n in nodes}
    edge_agg: dict[tuple[str, str, str], FlowEdge] = {}
    for tx in txs:
        for tr in tx.transfers:
            if tr.tx_status != "success":
                continue
            src = tr.from_addr if tr.from_addr in node_ids else "__other__"
            dst = tr.to_addr if tr.to_addr in node_ids else "__other__"
            if src == dst == "__other__":
                continue
            asset = tr.asset_symbol or tr.asset_type
            key = (src, dst, asset)
            if key in edge_agg:
                edge_agg[key].amount += tr.amount
                edge_agg[key].tx_hashes.append(tx.tx_hash)
            else:
                edge_agg[key] = FlowEdge(
                    source=src, target=dst, asset=asset,
                    amount=tr.amount, tx_hashes=[tx.tx_hash],
                )

    return FlowGraph(nodes=nodes, edges=list(edge_agg.values()))
