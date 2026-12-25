import os
from pathlib import Path

import aiofiles
import orjson

from app.models.report import AnalysisReport


async def write_report_files(report: AnalysisReport, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    await _atomic_write(out_dir / "meta.json", orjson.dumps(report.meta.model_dump(mode="json")))
    await _atomic_write(out_dir / "summary.json", orjson.dumps(report.summary.model_dump(mode="json")))
    await _atomic_write(out_dir / "statistics.json", orjson.dumps(report.statistics.model_dump(mode="json")))
    await _atomic_write(out_dir / "flow.json", orjson.dumps(report.flow.model_dump(mode="json")))
    await _atomic_write(out_dir / "anomalies.json",
                        orjson.dumps([a.model_dump(mode="json") for a in report.anomalies]))
    await _atomic_write(out_dir / "contracts.json", orjson.dumps(
        {k: v.model_dump(mode="json") for k, v in report.contracts.items()}))
    await _atomic_write(out_dir / "approvals.json",
                        orjson.dumps(report.approvals.model_dump(mode="json")))
    await _atomic_write(out_dir / "clusters.json",
                        orjson.dumps(report.clusters.model_dump(mode="json")))
    await _atomic_write(out_dir / "activity_pattern.json",
                        orjson.dumps(report.activity_pattern.model_dump(mode="json")))
    await _atomic_write(out_dir / "activity_period.json", orjson.dumps({
        "active_period_days": report.summary.active_period_days,
        "days_since_last_tx": report.summary.days_since_last_tx,
        "is_currently_active": report.summary.is_currently_active,
    }))
    await _atomic_write(out_dir / "gas.json",
                        orjson.dumps(report.gas_analysis.model_dump(mode="json")))
    await _atomic_write(out_dir / "failures.json",
                        orjson.dumps(report.failures.model_dump(mode="json")))
    await _atomic_write(out_dir / "sanctions.json",
                        orjson.dumps(report.sanctions.model_dump(mode="json")))
    await _write_jsonl(out_dir / "transactions.jsonl",
                       (tx.model_dump(mode="json") for tx in report.transactions))
    await _write_jsonl(out_dir / "traces.jsonl",
                       ({"tx_hash": k, "traces": [t.model_dump(mode="json") for t in v]}
                        for k, v in report.traces.items()))
    await _write_jsonl(out_dir / "logs.jsonl",
                       ({"tx_hash": k, "logs": [l.model_dump(mode="json") for l in v]}
                        for k, v in report.logs.items()))


async def _atomic_write(path: Path, data: bytes) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    try:
        async with aiofiles.open(tmp, "wb") as f:
            await f.write(data)
            await f.flush()
            try:
                os.fsync(f.fileno())
            except (AttributeError, OSError):
                pass
        os.replace(tmp, path)
    except Exception:
        try:
            tmp.unlink()
        except FileNotFoundError:
            pass
        raise


async def _write_jsonl(path: Path, rows) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    try:
        async with aiofiles.open(tmp, "wb") as f:
            buf: list[bytes] = []
            for row in rows:
                buf.append(orjson.dumps(row))
                if len(buf) >= 100:
                    await f.write(b"\n".join(buf) + b"\n")
                    buf.clear()
            if buf:
                await f.write(b"\n".join(buf) + b"\n")
            await f.flush()
            try:
                os.fsync(f.fileno())
            except (AttributeError, OSError):
                pass
        os.replace(tmp, path)
    except Exception:
        try:
            tmp.unlink()
        except FileNotFoundError:
            pass
        raise
