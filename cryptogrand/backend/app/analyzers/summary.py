from decimal import Decimal

from app.models.activity import ActivityPeriod
from app.models.anomaly import Anomaly
from app.models.contract import ContractInfo
from app.models.statistics import Statistics
from app.models.summary import (
    AssetSummary, ContractStats, FeeSummary, Summary, SummaryCounts,
)
from app.models.transaction import Transaction


def summarize_contracts(contracts: dict[str, ContractInfo]) -> ContractStats:
    total = len(contracts)
    verified = sum(1 for c in contracts.values() if c.verified)
    return ContractStats(total=total, verified=verified, unverified=total - verified)


def build_summary(
    address: str,
    chain: str,
    txs: list[Transaction],
    anomalies: list[Anomaly],
    statistics: Statistics,
    contract_stats: ContractStats,
    active_period: ActivityPeriod,
) -> Summary:
    wallet = address.lower()
    incoming = outgoing = self_cnt = 0
    unique_cp: set[str] = set()
    unique_assets: set[str] = set()
    unique_tx: set[str] = set()
    asset_agg: dict[str, dict] = {}
    total_fees = 0

    for tx in txs:
        unique_tx.add(tx.tx_hash)
        if tx.from_addr.lower() == wallet:
            total_fees += int(tx.fee_wei)
        for tr in tx.transfers:
            if tr.tx_status != "success":
                continue
            if tr.direction == "in":
                incoming += 1
            elif tr.direction == "out":
                outgoing += 1
            else:
                self_cnt += 1
            cp = tr.to_addr if tr.direction == "out" else tr.from_addr
            unique_cp.add(cp.lower())
            sym = tr.asset_symbol or tr.asset_type
            unique_assets.add(sym)
            agg = asset_agg.setdefault(sym, {
                "address": tr.asset_address, "decimals": tr.decimals,
                "tx_count": 0, "volume": Decimal(0),
            })
            agg["tx_count"] += 1
            agg["volume"] += tr.amount

    assets = [
        AssetSummary(symbol=s, address=v["address"], decimals=v["decimals"],
                     tx_count=v["tx_count"], volume=v["volume"])
        for s, v in asset_agg.items()
    ]
    assets.sort(key=lambda a: -a.volume)

    sev = {"high": 0, "medium": 0, "low": 0}
    for a in anomalies:
        sev[a.severity] = sev.get(a.severity, 0) + 1

    risk = 0.0
    if anomalies:
        risk = min(1.0, sev["high"] * 0.3 + sev["medium"] * 0.1 + sev["low"] * 0.02)

    first = min((t.block_time for t in txs), default=None)
    last = max((t.block_time for t in txs), default=None)

    return Summary(
        address=address, chain=chain,
        first_tx=first, last_tx=last,
        counts=SummaryCounts(
            total_transfers=incoming + outgoing + self_cnt,
            incoming=incoming, outgoing=outgoing, self=self_cnt,
            unique_tx=len(unique_tx),
            unique_counterparties=len(unique_cp),
            unique_assets=len(unique_assets),
        ),
        fees=FeeSummary(total_wei=str(total_fees)),
        assets=assets,
        top_counterparties=statistics.top_counterparties[:10],
        risk_score=risk,
        anomaly_counts=sev,
        contract_stats=contract_stats,
        active_period_days=active_period.active_period_days,
        days_since_last_tx=active_period.days_since_last_tx,
        is_currently_active=active_period.is_currently_active,
    )
