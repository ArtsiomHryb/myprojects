import re
from collections import defaultdict
from decimal import Decimal

from app.analyzers.config_loader import get_counterparties_registry
from app.models.clusters import ClusterAnalysis, CounterpartyCluster
from app.models.transaction import Transaction


def _label_prefix(label: str) -> str:
    return re.sub(r"\s+\d+$", "", label).strip()


def analyze_clusters(txs: list[Transaction], address: str) -> ClusterAnalysis:
    reg = get_counterparties_registry()
    wallet = address.lower()

    by_prefix: dict[str, list[str]] = defaultdict(list)
    volumes: dict[str, Decimal] = defaultdict(lambda: Decimal(0))
    tx_counts: dict[str, int] = defaultdict(int)

    for tx in txs:
        for tr in tx.transfers:
            if tr.tx_status != "success":
                continue
            cp = tr.to_addr if tr.direction == "out" else tr.from_addr
            if cp.lower() == wallet:
                continue
            volumes[cp] += tr.amount
            tx_counts[cp] += 1
            info = reg.get(cp.lower())
            if info:
                prefix = _label_prefix(info[0])
                by_prefix[prefix].append(cp)

    clusters: list[CounterpartyCluster] = []
    for prefix, addrs in by_prefix.items():
        unique = list(set(addrs))
        if len(unique) < 2:
            continue
        info = reg.get(unique[0].lower())
        category = info[1] if info else "unknown"
        clusters.append(CounterpartyCluster(
            label=prefix, category=category, addresses=unique,
            shared_evidence="label_prefix_match",
            confidence=0.85 if category == "exchange" else 0.6,
            total_volume=str(sum(volumes[a] for a in unique)),
            tx_count=sum(tx_counts[a] for a in unique),
        ))

    clusters.sort(key=lambda c: -c.tx_count)
    return ClusterAnalysis(
        clusters=clusters,
        total_addresses_clustered=sum(len(c.addresses) for c in clusters),
    )
