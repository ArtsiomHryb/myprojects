from collections import defaultdict
from decimal import Decimal

from app.models.statistics import (
    AssetShare, CounterpartyStat, FeeBucket, HeatmapCell,
    MonthBucket, Statistics, TimelineBucket,
)
from app.models.transaction import Transaction


def compute_statistics(txs: list[Transaction], address: str) -> Statistics:
    by_day: dict = defaultdict(lambda: {"tx_count": 0, "vol": defaultdict(lambda: Decimal(0))})
    by_asset: dict[str, dict] = defaultdict(
        lambda: {"tx_count": 0, "vol": Decimal(0), "address": None}
    )
    by_month: dict[str, dict] = defaultdict(
        lambda: {"in_count": 0, "out_count": 0, "in_vol": Decimal(0), "out_vol": Decimal(0)}
    )
    by_cp: dict[str, dict] = defaultdict(lambda: {"tx_count": 0, "vol": Decimal(0)})
    fees_by_day: dict = defaultdict(lambda: {"fee": 0, "tx": set()})
    heatmap: dict[tuple[int, int], int] = defaultdict(int)

    seen_tx_for_fee: set[str] = set()

    for tx in txs:
        d = tx.block_time.date()
        m = tx.block_time.strftime("%Y-%m")
        wd = tx.block_time.weekday()
        hr = tx.block_time.hour

        by_day[d]["tx_count"] += 1
        heatmap[(wd, hr)] += 1
        if tx.from_addr.lower() == address.lower() and tx.tx_hash not in seen_tx_for_fee:
            fees_by_day[d]["fee"] += int(tx.fee_wei)
            fees_by_day[d]["tx"].add(tx.tx_hash)
            seen_tx_for_fee.add(tx.tx_hash)

        for tr in tx.transfers:
            if tr.tx_status != "success":
                continue
            sym = tr.asset_symbol or tr.asset_type
            by_day[d]["vol"][sym] += tr.amount
            by_asset[sym]["tx_count"] += 1
            by_asset[sym]["vol"] += tr.amount
            by_asset[sym]["address"] = tr.asset_address

            if tr.direction == "in":
                by_month[m]["in_count"] += 1
                by_month[m]["in_vol"] += tr.amount
            elif tr.direction == "out":
                by_month[m]["out_count"] += 1
                by_month[m]["out_vol"] += tr.amount

            cp = tr.to_addr if tr.direction == "out" else tr.from_addr
            by_cp[cp]["tx_count"] += 1
            by_cp[cp]["vol"] += tr.amount

    total_vol = sum((v["vol"] for v in by_asset.values()), Decimal(0))
    assets = [
        AssetShare(
            symbol=s, address=v["address"],
            tx_count=v["tx_count"], volume=v["vol"],
            share=float(v["vol"] / total_vol) if total_vol > 0 else 0.0,
        )
        for s, v in by_asset.items()
    ]
    assets.sort(key=lambda a: -a.share)

    top_cp = sorted(by_cp.items(), key=lambda x: -x[1]["vol"])[:20]
    counterparties = [
        CounterpartyStat(
            address=cp, label=None, category="unknown",
            tx_count=v["tx_count"], volume=v["vol"],
        )
        for cp, v in top_cp
    ]

    return Statistics(
        activity_timeline=[
            TimelineBucket(date=d, tx_count=v["tx_count"],
                           volume_by_asset=dict(v["vol"]))
            for d, v in sorted(by_day.items())
        ],
        asset_distribution=assets,
        in_out_by_month=[
            MonthBucket(month=m, in_count=v["in_count"], out_count=v["out_count"],
                        in_volume=v["in_vol"], out_volume=v["out_vol"])
            for m, v in sorted(by_month.items())
        ],
        top_counterparties=counterparties,
        fees_by_day=[
            FeeBucket(date=d, total_fee_wei=str(v["fee"]), tx_count=len(v["tx"]))
            for d, v in sorted(fees_by_day.items())
        ],
        activity_heatmap=[
            HeatmapCell(weekday=wd, hour=hr, count=c)
            for (wd, hr), c in sorted(heatmap.items())
        ],
    )
