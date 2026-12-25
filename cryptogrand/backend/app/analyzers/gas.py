from statistics import median
from app.models.gas import GasAnalysis
from app.models.transaction import Transaction


def analyze_gas(txs: list[Transaction], address: str) -> GasAnalysis:
    wallet = address.lower()
    own_txs = [t for t in txs if t.from_addr.lower() == wallet]
    if not own_txs:
        return GasAnalysis(
            total_paid_wei="0", avg_gas_price_gwei=0.0, median_gas_price_gwei=0.0,
            overpaid_wei="0", most_expensive_tx=None,
            most_expensive_fee_wei=None, tx_count=0,
        )

    total = sum(int(t.fee_wei) for t in own_txs)
    prices = [int(t.gas_price_wei) for t in own_txs]
    avg_gwei = sum(prices) / len(prices) / 1e9
    median_gwei = median(prices) / 1e9
    median_wei = int(median(prices))
    overpaid = sum(max(0, int(t.gas_price_wei) - median_wei) * t.gas_used for t in own_txs)
    most = max(own_txs, key=lambda t: int(t.fee_wei))

    return GasAnalysis(
        total_paid_wei=str(total),
        avg_gas_price_gwei=round(avg_gwei, 3),
        median_gas_price_gwei=round(median_gwei, 3),
        overpaid_wei=str(overpaid),
        most_expensive_tx=most.tx_hash,
        most_expensive_fee_wei=most.fee_wei,
        tx_count=len(own_txs),
    )
