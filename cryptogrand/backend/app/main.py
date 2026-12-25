import asyncio
import logging
import os
import sqlite3
import uuid
from contextlib import asynccontextmanager, closing
from datetime import datetime
from pathlib import Path
from typing import Literal

import orjson
from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from web3 import Web3

from app.analyzers.chain_detect import detect_chain
from app.config import get_settings
from app.jobs import JobManager
from app.pipeline import run_pipeline
from app.reporters.index_builder import build_index
from app.reporters.split_writer import write_report_files

logging.basicConfig(level=get_settings().log_level)
logger = logging.getLogger("cryptogrand")

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
FRONTEND_DIR = BASE_DIR / "frontend" / "dist"
JOBS_DIR = DATA_DIR / "jobs"
DB_PATH = DATA_DIR / "cryptogrand.sqlite"

job_manager = JobManager(DB_PATH, JOBS_DIR, get_settings().jobs_ttl_days)
_background_tasks: set[asyncio.Task] = set()


@asynccontextmanager
async def lifespan(app: FastAPI):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not get_settings().etherscan_api_key:
        logger.warning("ETHERSCAN_API_KEY not set — analysis will fail with 400")
    yield


app = FastAPI(
    title="CRYPTOGRAND",
    description="On-chain wallet analyzer — local, portable",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://127\.0\.0\.1(:\d+)?",
    allow_methods=["*"], allow_headers=["*"], allow_credentials=False,
)


class AnalyzeRequest(BaseModel):
    address: str
    chain: Literal["ethereum", "polygon", "arbitrum", "optimism", "base"] = "ethereum"
    depth: Literal["quick", "full", "deep"] = "full"


class DetectChainRequest(BaseModel):
    address: str


def _spawn(coro) -> asyncio.Task:
    t = asyncio.create_task(coro)
    _background_tasks.add(t)
    t.add_done_callback(_background_tasks.discard)
    return t


@app.post("/api/detect-chain")
async def detect_chain_endpoint(req: DetectChainRequest):
    if not Web3.is_address(req.address):
        raise HTTPException(400, "Invalid EVM address")
    checksum = Web3.to_checksum_address(req.address)
    return await detect_chain(checksum)


@app.post("/api/analyze")
async def analyze(req: AnalyzeRequest):
    if not get_settings().etherscan_api_key:
        raise HTTPException(400, "ETHERSCAN_API_KEY is not configured")
    if not Web3.is_address(req.address):
        raise HTTPException(400, "Invalid EVM address")
    checksum = Web3.to_checksum_address(req.address)

    existing = job_manager.find_active(checksum, req.chain)
    if existing:
        return {
            "job_id": existing["job_id"], "address": checksum,
            "status_url": f"/api/job/{existing['job_id']}",
            "ws_url": f"/ws/job/{existing['job_id']}",
        }

    if job_manager.active_count() >= get_settings().max_concurrent_jobs:
        raise HTTPException(429, "Too many concurrent jobs")

    job_id = uuid.uuid4().hex[:12]
    try:
        job_manager.create(job_id, checksum, req.chain, req.depth)
    except RuntimeError as e:
        raise HTTPException(500, str(e))
    _spawn(_run_job(job_id, checksum, req.chain, req.depth))
    return {
        "job_id": job_id, "address": checksum,
        "status_url": f"/api/job/{job_id}",
        "ws_url": f"/ws/job/{job_id}",
    }


async def _run_job(job_id: str, address: str, chain: str, depth: str) -> None:
    log = logging.LoggerAdapter(logger, {"job_id": job_id})
    try:
        async def on_progress(stage: str, progress: float):
            await job_manager.update_progress(job_id, stage, progress)

        report = await run_pipeline(address, chain, depth, on_progress)
        out_dir = job_manager.report_dir(job_id)
        await asyncio.to_thread(build_index, report, out_dir / "index.sqlite")
        await write_report_files(report, out_dir)
        (out_dir / ".SUCCESS").touch()
        await job_manager.finalize(job_id)
    except Exception as e:
        log.exception("Job failed")
        await job_manager.finalize(job_id, error=str(e))


@app.get("/api/job/{job_id}")
async def get_job(job_id: str):
    s = job_manager.get(job_id)
    if not s:
        raise HTTPException(404)
    return s


@app.websocket("/ws/job/{job_id}")
async def ws_job(ws: WebSocket, job_id: str):
    if not job_manager.get(job_id):
        await ws.close(code=4404)
        return
    await ws.accept()
    job_manager.subscribe(job_id, ws)
    try:
        await ws.send_json(job_manager.get(job_id))
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        job_manager.unsubscribe(job_id, ws)


def _job_dir(job_id: str) -> Path:
    s = job_manager.get(job_id)
    if not s:
        raise HTTPException(404)
    rd = s.get("report_dir")
    if not rd:
        raise HTTPException(500, "Job has no report directory")
    d = Path(rd)
    if s.get("status") != "done" and not (d / ".SUCCESS").exists():
        raise HTTPException(409, f"Job status: {s.get('status')}")
    return d


def _read_json(path: Path, expected_type: type = dict):
    try:
        data = orjson.loads(path.read_bytes())
    except FileNotFoundError:
        raise HTTPException(410, "Report expired")
    except orjson.JSONDecodeError as e:
        raise HTTPException(500, f"Corrupt report file: {e}")
    if not isinstance(data, expected_type):
        raise HTTPException(500, "Unexpected report format")
    return data


def _row_to_transfer(row: sqlite3.Row) -> dict:
    d = dict(row)
    d["fee_paid_by_target"] = bool(d["fee_paid_by_target"])
    d["is_contract_call"] = bool(d["is_contract_call"])
    d["fee_wei"] = d["fee_wei"] or None
    d.pop("amount_num", None)
    return d


@app.get("/api/job/{job_id}/summary")
async def get_summary(job_id: str):
    return _read_json(_job_dir(job_id) / "summary.json")


@app.get("/api/job/{job_id}/statistics")
async def get_statistics(job_id: str):
    return _read_json(_job_dir(job_id) / "statistics.json")


@app.get("/api/job/{job_id}/flow")
async def get_flow(job_id: str, depth: int = Query(2, ge=1, le=3)):
    flow = _read_json(_job_dir(job_id) / "flow.json")
    if depth == 1:
        summary = _read_json(_job_dir(job_id) / "summary.json")
        target = summary["address"]
        keep = {target}
        for e in flow["edges"]:
            if e["target"] == target:
                keep.add(e["source"])
            if e["source"] == target:
                keep.add(e["target"])
        return {
            "nodes": [n for n in flow["nodes"] if n["id"] in keep],
            "edges": [e for e in flow["edges"]
                     if e["source"] in keep and e["target"] in keep],
        }
    return flow


@app.get("/api/job/{job_id}/anomalies")
async def get_anomalies(job_id: str,
                        severity: Literal["low", "medium", "high"] | None = None):
    anomalies = _read_json(_job_dir(job_id) / "anomalies.json", list)
    if severity:
        anomalies = [x for x in anomalies if x["severity"] == severity]
    return anomalies


@app.get("/api/job/{job_id}/approvals")
async def get_approvals(job_id: str):
    return _read_json(_job_dir(job_id) / "approvals.json")


@app.get("/api/job/{job_id}/clusters")
async def get_clusters(job_id: str):
    return _read_json(_job_dir(job_id) / "clusters.json")


@app.get("/api/job/{job_id}/activity")
async def get_activity(job_id: str):
    d = _job_dir(job_id)
    return {
        "pattern": _read_json(d / "activity_pattern.json"),
        "period": _read_json(d / "activity_period.json"),
    }


@app.get("/api/job/{job_id}/gas")
async def get_gas(job_id: str):
    return _read_json(_job_dir(job_id) / "gas.json")


@app.get("/api/job/{job_id}/failures")
async def get_failures(job_id: str):
    return _read_json(_job_dir(job_id) / "failures.json")


@app.get("/api/job/{job_id}/sanctions")
async def get_sanctions(job_id: str):
    return _read_json(_job_dir(job_id) / "sanctions.json")


@app.get("/api/job/{job_id}/transfers")
async def list_transfers(
    job_id: str,
    page: int = Query(1, ge=1, le=10_000),
    size: int = Query(100, ge=1, le=1000),
    asset: str | None = None,
    direction: Literal["in", "out", "self"] | None = None,
    status: Literal["success", "failed"] | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    sort: Literal["time_desc", "time_asc", "amount_desc"] = "time_desc",
):
    db_path = _job_dir(job_id) / "index.sqlite"
    where, params = [], []
    if asset:
        where.append("asset_symbol = ?"); params.append(asset)
    if direction:
        where.append("direction = ?"); params.append(direction)
    if status:
        where.append("tx_status = ?"); params.append(status)
    if from_date:
        where.append("block_time >= ?"); params.append(from_date.isoformat())
    if to_date:
        where.append("block_time <= ?"); params.append(to_date.isoformat())
    order = {
        "time_desc": "block_time DESC, block_number DESC",
        "time_asc": "block_time ASC, block_number ASC",
        "amount_desc": "amount_num DESC",
    }[sort]
    w = f"WHERE {' AND '.join(where)}" if where else ""

    with closing(sqlite3.connect(db_path, timeout=30.0)) as db:
        db.row_factory = sqlite3.Row
        total = db.execute(f"SELECT COUNT(*) FROM transfers {w}", params).fetchone()[0]
        rows = db.execute(
            f"SELECT * FROM transfers {w} ORDER BY {order} LIMIT ? OFFSET ?",
            params + [size, (page - 1) * size],
        ).fetchall()

    return {
        "items": [_row_to_transfer(r) for r in rows],
        "total": total, "page": page, "size": size, "sort": sort,
    }


@app.get("/api/job/{job_id}/transactions/{tx_hash}")
async def get_transaction(job_id: str, tx_hash: str):
    db_path = _job_dir(job_id) / "index.sqlite"
    target = tx_hash.lower()
    with closing(sqlite3.connect(db_path, timeout=30.0)) as db:
        db.row_factory = sqlite3.Row
        tx_row = db.execute("SELECT payload FROM transactions WHERE tx_hash = ?",
                            (target,)).fetchone()
        if not tx_row:
            raise HTTPException(404)
        traces_row = db.execute("SELECT payload FROM traces WHERE tx_hash = ?",
                                (target,)).fetchone()
        logs_row = db.execute("SELECT payload FROM logs WHERE tx_hash = ?",
                              (target,)).fetchone()

    tx = orjson.loads(tx_row["payload"])
    traces = orjson.loads(traces_row["payload"]) if traces_row else []
    logs = orjson.loads(logs_row["payload"]) if logs_row else []
    contracts = _read_json(_job_dir(job_id) / "contracts.json")
    return {
        "transaction": tx, "traces": traces, "logs": logs,
        "contract": contracts.get(tx.get("to_addr") or ""),
    }


@app.get("/api/job/{job_id}/report/brief")
async def get_brief(job_id: str):
    d = _job_dir(job_id)
    s = _read_json(d / "summary.json")
    a = _read_json(d / "anomalies.json", list)
    return {
        "address": s["address"], "chain": s["chain"],
        "period": {"from": s["first_tx"], "to": s["last_tx"]},
        "counts": s["counts"],
        "top_assets": s["assets"][:5],
        "top_counterparties": s.get("top_counterparties", [])[:5],
        "anomalies_high": [x for x in a if x["severity"] == "high"],
        "anomalies_medium": [x for x in a if x["severity"] == "medium"],
        "risk_score": s.get("risk_score", 0.0),
    }


@app.get("/api/job/{job_id}/report")
async def export_report(job_id: str, format: Literal["json", "html"] = "json"):
    d = _job_dir(job_id)
    if format == "json":
        from app.reporters.merge_json import merge_to_file
        out = d / "report.json"
        if not out.exists():
            await merge_to_file(d, out)
        return FileResponse(out, media_type="application/json",
                            filename=f"{job_id}.json")
    from app.reporters.html_single import render_html_single
    p = d / "report.html"
    if not p.exists():
        from app.reporters.merge_json import merge_to_dict
        full = await merge_to_dict(d)
        render_html_single(full, p)
    return FileResponse(p, media_type="text/html", filename=f"{job_id}.html")


@app.get("/api/stats")
async def get_stats():
    jobs_count = 0
    disk = 0
    if JOBS_DIR.exists():
        for p in JOBS_DIR.iterdir():
            if p.is_dir():
                jobs_count += 1
                for f in p.rglob("*"):
                    if f.is_file():
                        disk += f.stat().st_size
    return {"jobs_count": jobs_count, "disk_usage_bytes": disk}


@app.get("/api/config")
async def get_config():
    s = get_settings()
    return {
        "etherscan_key_set": bool(s.etherscan_api_key),
        "rpc_url_set": bool(s.eth_rpc_url),
        "dune_key_set": bool(s.dune_api_key),
    }


@app.post("/api/shutdown")
async def shutdown():
    try:
        with closing(sqlite3.connect(DB_PATH, timeout=30.0)) as c:
            c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except Exception:
        pass
    asyncio.get_running_loop().call_later(0.5, os._exit, 0)
    return {"ok": True}


if FRONTEND_DIR.exists() and (FRONTEND_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR / "assets"), name="assets")


@app.get("/{full_path:path}")
async def spa_fallback(full_path: str):
    if full_path.startswith(("api/", "ws/")):
        raise HTTPException(404)
    p = FRONTEND_DIR / full_path
    if p.is_file() and p.resolve().is_relative_to(FRONTEND_DIR.resolve()):
        return FileResponse(p)
    index = FRONTEND_DIR / "index.html"
    if index.exists():
        return FileResponse(index, media_type="text/html")
    return HTMLResponse(
        "<h1>CRYPTOGRAND — frontend not built</h1>"
        "<p>Run: <code>cd frontend && npm ci && npm run build</code></p>",
        status_code=503,
    )
