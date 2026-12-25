import sqlite3
from pathlib import Path
import orjson

from app.models.report import AnalysisReport


def build_index(report: AnalysisReport, db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(db_path, timeout=30.0)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA busy_timeout=30000")

    db.execute("""
        CREATE TABLE IF NOT EXISTS transfers (
            transfer_id TEXT PRIMARY KEY,
            tx_hash TEXT NOT NULL,
            block_number INTEGER NOT NULL,
            block_time TEXT NOT NULL,
            from_addr TEXT NOT NULL,
            to_addr TEXT NOT NULL,
            direction TEXT NOT NULL,
            asset_type TEXT NOT NULL,
            asset_symbol TEXT,
            asset_address TEXT,
            amount_raw TEXT NOT NULL,
            amount TEXT NOT NULL,
            amount_num REAL NOT NULL,
            decimals INTEGER NOT NULL,
            fee_wei TEXT,
            fee_paid_by_target INTEGER NOT NULL,
            gas_used INTEGER NOT NULL,
            gas_price_wei TEXT NOT NULL,
            tx_status TEXT NOT NULL,
            is_contract_call INTEGER NOT NULL
        )
    """)
    for col in ("block_time", "asset_symbol", "direction", "from_addr", "to_addr"):
        db.execute(f"CREATE INDEX IF NOT EXISTS idx_t_{col} ON transfers({col})")

    rows = []
    for tx in report.transactions:
        for tr in tx.transfers:
            rows.append((
                tr.transfer_id, tr.tx_hash, tr.block_number,
                tr.block_time.isoformat(), tr.from_addr, tr.to_addr,
                tr.direction, tr.asset_type, tr.asset_symbol, tr.asset_address,
                tr.amount_raw, str(tr.amount), float(tr.amount),
                tr.decimals, tr.fee_wei, int(tr.fee_paid_by_target),
                tr.gas_used, tr.gas_price_wei,
                tr.tx_status, int(tr.is_contract_call),
            ))
    db.executemany(
        "INSERT OR REPLACE INTO transfers VALUES (" + ",".join("?" * 20) + ")",
        rows,
    )

    db.execute("CREATE TABLE IF NOT EXISTS transactions (tx_hash TEXT PRIMARY KEY, payload TEXT NOT NULL)")
    db.executemany("INSERT OR REPLACE INTO transactions VALUES (?, ?)",
                   [(tx.tx_hash, orjson.dumps(tx.model_dump(mode="json")).decode())
                    for tx in report.transactions])

    db.execute("CREATE TABLE IF NOT EXISTS traces (tx_hash TEXT PRIMARY KEY, payload TEXT NOT NULL)")
    db.executemany("INSERT OR REPLACE INTO traces VALUES (?, ?)",
                   [(k, orjson.dumps([t.model_dump(mode="json") for t in v]).decode())
                    for k, v in report.traces.items()])

    db.execute("CREATE TABLE IF NOT EXISTS logs (tx_hash TEXT PRIMARY KEY, payload TEXT NOT NULL)")
    db.executemany("INSERT OR REPLACE INTO logs VALUES (?, ?)",
                   [(k, orjson.dumps([l.model_dump(mode="json") for l in v]).decode())
                    for k, v in report.logs.items()])

    db.commit()
    db.close()
