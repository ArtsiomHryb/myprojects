import asyncio
import logging
from typing import Awaitable, Callable

from app.analyzers import anomalies as anomaly_rules
from app.analyzers.activity import analyze_activity, analyze_activity_period
from app.analyzers.approvals import analyze_approvals
from app.analyzers.clusters import analyze_clusters
from app.analyzers.counterparties import enrich_analysis
from app.analyzers.failures import analyze_failures
from app.analyzers.flow import build_flow_graph
from app.analyzers.gas import analyze_gas
from app.analyzers.metrics import compute_statistics
from app.analyzers.sanctions import analyze_sanctions
from app.analyzers.summary import build_summary, summarize_contracts
from app.collectors.contracts import collect_contracts
from app.collectors.logs import collect_logs
from app.collectors.traces import collect_traces
from app.collectors.transactions import collect_transactions
from app.decoders.calldata import decode_calldata
from app.decoders.logs import decode_logs
from app.models.report import AnalysisReport, ReportMeta
from app.sources.registry import get_source

logger = logging.getLogger(__name__)
ProgressCallback = Callable[[str, float], Awaitable[None]]


async def _gather_traces(txs, source):
    sem = asyncio.Semaphore(10)

    async def fetch(tx):
        async with sem:
            return tx.tx_hash.lower(), await collect_traces(tx.tx_hash, source)

    results = await asyncio.gather(*(fetch(t) for t in txs), return_exceptions=True)
    out = {}
    for r in results:
        if isinstance(r, Exception):
            logger.warning("trace fetch failed: %s", r)
            continue
        h, traces = r
        out[h] = traces
    return out


async def _gather_logs(txs, source):
    sem = asyncio.Semaphore(10)

    async def fetch(tx):
        async with sem:
            return tx.tx_hash.lower(), await collect_logs(tx.tx_hash, source)

    results = await asyncio.gather(*(fetch(t) for t in txs), return_exceptions=True)
    out = {}
    for r in results:
        if isinstance(r, Exception):
            logger.warning("log fetch failed: %s", r)
            continue
        h, logs = r
        out[h] = logs
    return out


async def run_pipeline(address, chain, depth, on_progress: ProgressCallback) -> AnalysisReport:
    source = get_source(chain)

    await on_progress("transactions", 0.10)
    txs = await collect_transactions(address, source)

    traces_map, logs_map, contracts = {}, {}, {}
    if depth in ("full", "deep"):
        await on_progress("traces", 0.30)
        contract_txs = [
            t for t in txs
            if t.is_contract_call and (t.status == "success" or depth == "deep")
        ]
        traces_map = await _gather_traces(contract_txs, source)

        await on_progress("logs", 0.50)
        logs_map = await _gather_logs(contract_txs, source)

        await on_progress("contracts", 0.60)
        contracts = await collect_contracts(txs, source, chain)

        await on_progress("decode", 0.70)
        for tx in txs:
            if tx.is_contract_call:
                abi = contracts[tx.to_addr].abi if tx.to_addr in contracts else None
                tx.method = await decode_calldata(tx.input, abi)
        for h, logs in logs_map.items():
            logs_map[h] = decode_logs(logs, contracts)

    await on_progress("anomalies", 0.75)
    anomalies = await asyncio.to_thread(anomaly_rules.run_all, txs, traces_map, address)

    await on_progress("flow", 0.80)
    flow = await asyncio.to_thread(build_flow_graph, txs, address)

    await on_progress("statistics", 0.85)
    statistics = await asyncio.to_thread(compute_statistics, txs, address)

    flow, statistics = enrich_analysis(flow, statistics)

    await on_progress("approvals", 0.88)
    approvals = await asyncio.to_thread(analyze_approvals, logs_map, txs, address)

    await on_progress("clusters", 0.90)
    clusters = await asyncio.to_thread(analyze_clusters, txs, address)

    await on_progress("activity", 0.92)
    activity_pattern = await asyncio.to_thread(analyze_activity, txs)
    active_period = await asyncio.to_thread(analyze_activity_period, txs)

    await on_progress("gas", 0.94)
    gas_analysis = await asyncio.to_thread(analyze_gas, txs, address)

    await on_progress("failures", 0.95)
    failures = await asyncio.to_thread(analyze_failures, txs, traces_map)

    await on_progress("sanctions", 0.96)
    sanctions = await asyncio.to_thread(analyze_sanctions, txs, address)

    await on_progress("summary", 0.98)
    summary = await asyncio.to_thread(
        build_summary, address, chain, txs, anomalies, statistics,
        summarize_contracts(contracts), active_period,
    )

    return AnalysisReport(
        meta=ReportMeta(address=address, chain=chain, depth=depth),
        summary=summary, transactions=txs, traces=traces_map,
        logs=logs_map, contracts=contracts, anomalies=anomalies,
        flow=flow, statistics=statistics, approvals=approvals,
        clusters=clusters, activity_pattern=activity_pattern,
        gas_analysis=gas_analysis, failures=failures, sanctions=sanctions,
    )
