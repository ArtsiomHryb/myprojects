from collections import defaultdict
from decimal import Decimal

from app.analyzers.config_loader import get_sanctioned_addresses
from app.models.sanctions import SanctionsAnalysis, SanctionsMatch
from app.models.transaction import Transaction


def analyze_sanctions(txs: list[Transaction], address: str) -> SanctionsAnalysis:
    banned = get_sanctioned_addresses()
    if not banned:
        return SanctionsAnalysis(matches=[], total_matches=0, high_risk_tx_hashes=[])

    by_addr: dict[str, dict] = defaultdict(lambda: {
        "first": None, "last": None, "volume": Decimal(0),
        "assets": set(), "txs": set(),
    })

    for tx in txs:
        for tr in tx.transfers:
            if tr.tx_status != "success":
                continue
            for cand in (tr.from_addr, tr.to_addr):
                if cand.lower() in banned:
                    d = by_addr[cand]
                    if d["first"] is None or tx.block_time < d["first"]:
                        d["first"] = tx.block_time
                    if d["last"] is None or tx.block_time > d["last"]:
                        d["last"] = tx.block_time
                    d["volume"] += tr.amount
                    d["assets"].add(tr.asset_symbol or tr.asset_type)
                    d["txs"].add(tx.tx_hash)

    matches: list[SanctionsMatch] = []
    high_risk: list[str] = []
    for addr, info in by_addr.items():
        asset = sorted(info["assets"])[0] if info["assets"] else "unknown"
        matches.append(SanctionsMatch(
            address=addr, list_source="OFAC SDN",
            first_interaction=info["first"],
            last_interaction=info["last"],
            total_volume=str(info["volume"]), asset=asset,
            tx_count=len(info["txs"]),
        ))
        high_risk.extend(info["txs"])

    return SanctionsAnalysis(
        matches=matches,
        total_matches=len(matches),
        high_risk_tx_hashes=list(dict.fromkeys(high_risk)),
    )
