from app.analyzers.config_loader import get_counterparties_registry
from app.models.flow import FlowGraph
from app.models.statistics import Statistics


def enrich_analysis(
    flow: FlowGraph, statistics: Statistics,
) -> tuple[FlowGraph, Statistics]:
    reg = get_counterparties_registry()
    for node in flow.nodes:
        if node.id == "__other__":
            continue
        info = reg.get(node.id.lower())
        if info:
            node.label, node.category = info
    for cp in statistics.top_counterparties:
        info = reg.get(cp.address.lower())
        if info:
            cp.label, cp.category = info
    return flow, statistics
