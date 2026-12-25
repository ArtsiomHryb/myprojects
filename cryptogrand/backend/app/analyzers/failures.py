from collections import Counter
from app.models.failures import FailedTxSummary
from app.models.trace import Trace
from app.models.transaction import Transaction


def _collect_errors(traces: list[Trace]) -> list[str]:
    errors: list[str] = []

    def walk(node: Trace):
        if node.error:
            errors.append(node.error)
        for c in node.children:
            walk(c)

    for r in traces:
        walk(r)
    return errors


def analyze_failures(
    txs: list[Transaction], traces_map: dict[str, list[Trace]],
) -> FailedTxSummary:
    failed = [t for t in txs if t.status == "failed"]
    if not failed:
        return FailedTxSummary(count=0, total_fee_wei="0",
                               recent_hashes=[], common_revert_reasons=[])
    reasons: list[str] = []
    for tx in failed:
        reasons.extend(_collect_errors(traces_map.get(tx.tx_hash, [])))
    common = [r for r, _ in Counter(reasons).most_common(5)]
    return FailedTxSummary(
        count=len(failed),
        total_fee_wei=str(sum(int(t.fee_wei) for t in failed)),
        recent_hashes=[t.tx_hash for t in sorted(failed, key=lambda t: -t.block_number)[:10]],
        common_revert_reasons=common,
    )
