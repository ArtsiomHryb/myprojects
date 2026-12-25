from collections import defaultdict
from decimal import Decimal

from app.analyzers.config_loader import get_anomaly_rules, get_sanctioned_addresses
from app.models.anomaly import Anomaly
from app.models.trace import Trace
from app.models.transfer import Transfer
from app.models.transaction import Transaction


def _load_rules() -> dict:
    return get_anomaly_rules()


def _sanctioned() -> set[str]:
    return get_sanctioned_addresses()


def _asset_key(tr: Transfer) -> str:
    return tr.asset_address or f"native:{tr.asset_type}"


def rule_new_counterparty(txs: list[Transaction], address: str) -> list[Anomaly]:
    cfg = _load_rules().get("new_counterparty", {})
    if not cfg.get("enabled"):
        return []
    if len(txs) < 2:
        return []

    all_cp = set()
    for tx in txs:
        for tr in tx.transfers:
            if tr.tx_status != "success":
                continue
            cp = tr.to_addr if tr.direction == "out" else tr.from_addr
            all_cp.add(cp)
    if len(all_cp) > cfg.get("max_counterparties_threshold", 1000):
        return []

    warmup = min(cfg.get("warmup", 10), max(1, len(txs) // 10))
    ordered = sorted(txs, key=lambda t: t.block_time)

    baseline: set[str] = set()
    for tx in ordered[:warmup]:
        for tr in tx.transfers:
            cp = tr.to_addr if tr.direction == "out" else tr.from_addr
            baseline.add(cp.lower())

    seen: set[str] = set()
    out: list[Anomaly] = []
    for tx in ordered[warmup:]:
        for tr in tx.transfers:
            if tr.tx_status != "success":
                continue
            cp = (tr.to_addr if tr.direction == "out" else tr.from_addr).lower()
            if cp in baseline or cp in seen:
                continue
            seen.add(cp)
            out.append(Anomaly(
                type="new_counterparty",
                severity=cfg.get("severity", "medium"),
                rule="address_not_seen_in_baseline",
                evidence_tx_hash=tx.tx_hash,
                description=f"New counterparty {cp[:10]}… outside baseline",
            ))
    return out


def rule_amount_outlier(txs: list[Transaction], address: str) -> list[Anomaly]:
    cfg = _load_rules().get("amount_outlier", {})
    if not cfg.get("enabled"):
        return []
    k = Decimal(str(cfg.get("k", 3.0)))
    min_samples = cfg.get("min_samples", 5)

    by_asset: dict[str, list[Decimal]] = defaultdict(list)
    for tx in txs:
        for tr in tx.transfers:
            if tr.tx_status != "success":
                continue
            by_asset[_asset_key(tr)].append(tr.amount)

    thresholds: dict[str, Decimal] = {}
    for key, amounts in by_asset.items():
        if len(amounts) < min_samples:
            continue
        n = Decimal(len(amounts))
        mean = sum(amounts, Decimal(0)) / n
        var = sum(((d := a - mean) * d for a in amounts), Decimal(0)) / n
        std = var.sqrt()
        thresholds[key] = mean + k * std

    out: list[Anomaly] = []
    for tx in txs:
        for tr in tx.transfers:
            if tr.tx_status != "success":
                continue
            thr = thresholds.get(_asset_key(tr))
            if thr is not None and tr.amount > thr:
                out.append(Anomaly(
                    type="amount_outlier",
                    severity=cfg.get("severity", "medium"),
                    rule=f"amount_gt_mean_plus_{k}std",
                    evidence_tx_hash=tx.tx_hash,
                    description=f"Amount {tr.amount} {tr.asset_symbol} exceeds outlier threshold",
                ))
    return out


def rule_deep_trace_tree(traces: dict[str, list[Trace]]) -> list[Anomaly]:
    cfg = _load_rules().get("deep_trace_tree", {})
    if not cfg.get("enabled"):
        return []
    max_depth = cfg.get("max_depth", 5)

    def _depth(node: Trace) -> int:
        if not node.children:
            return node.depth
        return max(_depth(c) for c in node.children)

    out: list[Anomaly] = []
    for tx_hash, roots in traces.items():
        if not roots:
            continue
        d = max(_depth(r) for r in roots)
        if d > max_depth:
            out.append(Anomaly(
                type="deep_trace_tree",
                severity=cfg.get("severity", "low"),
                rule=f"max_depth_gt_{max_depth}",
                evidence_tx_hash=tx_hash,
                description=f"Trace depth {d} exceeds {max_depth}",
            ))
    return out


def rule_high_revert_rate(txs: list[Transaction], address: str) -> list[Anomaly]:
    cfg = _load_rules().get("high_revert_rate", {})
    if not cfg.get("enabled"):
        return []
    min_count = cfg.get("min_count", 10)
    max_rate = cfg.get("max_fail_rate", 0.3)
    out_txs = [t for t in txs if t.direction in ("out", "mixed")]
    if len(out_txs) < min_count:
        return []
    failed = sum(1 for t in out_txs if t.status == "failed")
    rate = failed / len(out_txs)
    if rate <= max_rate:
        return []
    return [Anomaly(
        type="high_revert_rate",
        severity=cfg.get("severity", "medium"),
        rule=f"fail_rate_gt_{max_rate}",
        evidence_tx_hash=next((t.tx_hash for t in out_txs if t.status == "failed"), ""),
        description=f"Revert rate {rate:.1%} ({failed}/{len(out_txs)})",
    )]


def rule_sanctioned_counterparty(txs: list[Transaction], address: str) -> list[Anomaly]:
    cfg = _load_rules().get("sanctioned_counterparty", {})
    if not cfg.get("enabled"):
        return []
    banned = _sanctioned()
    if not banned:
        return []
    out: list[Anomaly] = []
    for tx in txs:
        hits = [tr for tr in tx.transfers
                if tr.tx_status == "success" and
                (tr.from_addr.lower() in banned or tr.to_addr.lower() in banned)]
        if hits:
            out.append(Anomaly(
                type="sanctioned_counterparty",
                severity=cfg.get("severity", "high"),
                rule="address_in_sanctions_list",
                evidence_tx_hash=tx.tx_hash,
                description="Sanctioned counterparty in tx",
            ))
    return out


def run_all(txs, traces, address) -> list[Anomaly]:
    out: list[Anomaly] = []
    out += rule_new_counterparty(txs, address)
    out += rule_amount_outlier(txs, address)
    out += rule_deep_trace_tree(traces)
    out += rule_high_revert_rate(txs, address)
    out += rule_sanctioned_counterparty(txs, address)
    return out
