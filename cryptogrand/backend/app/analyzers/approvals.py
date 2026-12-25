from web3 import Web3

from app.models.approvals import ApprovalAnalysis, ApprovalEvent
from app.models.log import LogEntry
from app.models.transaction import Transaction

APPROVAL_TOPIC = "0x8c5be1e5ebec7d5bd14f71427d1e84f3dd0314c0f7b2291e5b200ac8c7c3b925"


def analyze_approvals(logs_map, txs, address) -> ApprovalAnalysis:
    wallet = address.lower()
    tx_by_hash = {t.tx_hash: t for t in txs}

    token_symbols: dict[str, str] = {}
    for tx in txs:
        for tr in tx.transfers:
            if tr.asset_address and tr.asset_symbol:
                token_symbols[tr.asset_address.lower()] = tr.asset_symbol

    raw: list[tuple[str, str, str, str, int, int, str]] = []
    for tx_hash, logs in logs_map.items():
        tx = tx_by_hash.get(tx_hash)
        if not tx:
            continue
        for log in logs:
            if not log.topics or log.topics[0].lower() != APPROVAL_TOPIC:
                continue
            if len(log.topics) < 3:
                continue
            owner = "0x" + log.topics[1][-40:]
            if owner.lower() != wallet:
                continue
            spender = "0x" + log.topics[2][-40:]
            try:
                amount_int = int(log.data, 16) if log.data and log.data != "0x" else 0
            except ValueError:
                continue
            raw.append((
                log.address, owner, spender, str(amount_int),
                tx.block_number, log.log_index, tx_hash,
            ))

    raw.sort(key=lambda x: (x[4], x[5]))

    latest: dict[tuple[str, str], tuple[int, int]] = {}
    for token, _, spender, _, block, log_index, _ in raw:
        latest[(token.lower(), spender.lower())] = (block, log_index)

    MAX_UINT = (1 << 256) - 1
    HALF_MAX = MAX_UINT // 2

    events: list[ApprovalEvent] = []
    for token, _, spender, amount_str, block, log_index, tx_hash in raw:
        tx = tx_by_hash.get(tx_hash)
        if not tx:
            continue
        amount_int = int(amount_str)
        is_unlimited = amount_int >= HALF_MAX
        last_seen = latest.get((token.lower(), spender.lower()), (0, 0))
        active = (last_seen == (block, log_index)) and amount_int > 0

        events.append(ApprovalEvent(
            token_symbol=token_symbols.get(token.lower()),
            token_address=Web3.to_checksum_address(token),
            spender=Web3.to_checksum_address(spender),
            amount=amount_str,
            is_unlimited=is_unlimited,
            tx_hash=tx_hash,
            block_time=tx.block_time,
            active=active,
        ))

    return ApprovalAnalysis(
        approvals=events,
        unlimited_count=sum(1 for e in events if e.is_unlimited and e.active),
        unique_spenders=len({e.spender.lower() for e in events}),
        unique_tokens=len({e.token_address.lower() for e in events}),
    )
