#!/usr/bin/env bash
set -euo pipefail

cd ~/myprojects/cryptogrand

echo "=== CRYPTOGRAND — bootstrap backend ==="

# ─────────────────────────────────────────────────────────────────
# MODELS (22 files)
# ─────────────────────────────────────────────────────────────────

cat > backend/app/models/transfer.py << 'EOF'
from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel


class Transfer(BaseModel):
    transfer_id: str
    tx_hash: str
    block_number: int
    block_time: datetime
    from_addr: str
    to_addr: str
    direction: Literal["in", "out", "self"]
    asset_type: Literal["native", "erc20", "erc721", "erc1155"]
    asset_symbol: str | None
    asset_address: str | None
    amount_raw: str
    amount: Decimal
    decimals: int
    fee_wei: str | None
    fee_paid_by_target: bool
    gas_used: int
    gas_price_wei: str
    tx_status: Literal["success", "failed"]
    is_contract_call: bool
EOF

cat > backend/app/models/transaction.py << 'EOF'
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field
from app.models.transfer import Transfer


class MethodInfo(BaseModel):
    selector: str
    name: str | None
    decoded: bool
    args: dict | None


class Transaction(BaseModel):
    tx_hash: str
    block_number: int
    block_time: datetime
    from_addr: str
    to_addr: str | None
    value_wei: str
    input: str
    input_preview: str = ""
    input_hash: str = ""
    gas_used: int
    gas_price_wei: str
    fee_wei: str
    status: Literal["success", "failed"]
    is_contract_call: bool
    is_contract_creation: bool = False
    method: MethodInfo | None = None
    transfers: list[Transfer] = Field(default_factory=list)
    direction: Literal["in", "out", "mixed", "self"]
EOF

cat > backend/app/models/trace.py << 'EOF'
from typing import Literal
from pydantic import BaseModel


class Trace(BaseModel):
    tx_hash: str
    trace_id: str
    depth: int
    from_addr: str
    to_addr: str
    call_type: Literal["CALL", "DELEGATECALL", "STATICCALL", "CREATE", "CREATE2", "SELFDESTRUCT"]
    value_wei: str
    gas: int
    error: str | None = None
    input_selector: str | None = None
    children: list["Trace"] = []


Trace.model_rebuild()
EOF

cat > backend/app/models/log.py << 'EOF'
from pydantic import BaseModel


class LogEntry(BaseModel):
    tx_hash: str
    log_index: int
    address: str
    topics: list[str]
    data: str
    event_name: str | None = None
    decoded: bool = False
    args: dict | None = None
EOF

cat > backend/app/models/contract.py << 'EOF'
from pydantic import BaseModel


class ContractInfo(BaseModel):
    address: str
    abi: list[dict] | None
    verified: bool
    source_url: str | None
    source_code_available: bool
EOF

cat > backend/app/models/anomaly.py << 'EOF'
from typing import Literal
from pydantic import BaseModel


class Anomaly(BaseModel):
    type: str
    severity: Literal["low", "medium", "high"]
    rule: str
    evidence_tx_hash: str
    description: str
EOF

cat > backend/app/models/flow.py << 'EOF'
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel


class FlowNode(BaseModel):
    id: str
    label: str
    category: str
    volume: Decimal
    tx_count: int
    in_count: int = 0
    out_count: int = 0
    first_seen: datetime | None = None
    last_seen: datetime | None = None


class FlowEdge(BaseModel):
    source: str
    target: str
    asset: str
    amount: Decimal
    tx_hashes: list[str]


class FlowGraph(BaseModel):
    nodes: list[FlowNode]
    edges: list[FlowEdge]
EOF

cat > backend/app/models/statistics.py << 'EOF'
from datetime import date
from decimal import Decimal
from pydantic import BaseModel


class TimelineBucket(BaseModel):
    date: date
    tx_count: int
    volume_by_asset: dict[str, Decimal]


class AssetShare(BaseModel):
    symbol: str
    address: str | None
    tx_count: int
    volume: Decimal
    share: float


class MonthBucket(BaseModel):
    month: str
    in_count: int
    out_count: int
    in_volume: Decimal
    out_volume: Decimal


class CounterpartyStat(BaseModel):
    address: str
    label: str | None = None
    category: str = "unknown"
    tx_count: int
    volume: Decimal


class FeeBucket(BaseModel):
    date: date
    total_fee_wei: str
    tx_count: int


class HeatmapCell(BaseModel):
    weekday: int
    hour: int
    count: int


class Statistics(BaseModel):
    activity_timeline: list[TimelineBucket]
    asset_distribution: list[AssetShare]
    in_out_by_month: list[MonthBucket]
    top_counterparties: list[CounterpartyStat]
    fees_by_day: list[FeeBucket]
    activity_heatmap: list[HeatmapCell]
EOF

cat > backend/app/models/summary.py << 'EOF'
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel
from app.models.statistics import CounterpartyStat


class SummaryCounts(BaseModel):
    total_transfers: int
    incoming: int
    outgoing: int
    self: int
    unique_tx: int
    unique_counterparties: int
    unique_assets: int


class FeeSummary(BaseModel):
    total_wei: str


class AssetSummary(BaseModel):
    symbol: str
    address: str | None
    decimals: int
    tx_count: int
    volume: Decimal


class ContractStats(BaseModel):
    total: int
    verified: int
    unverified: int


class Summary(BaseModel):
    address: str
    chain: str
    label: str | None = None
    category: str = "unknown"
    first_tx: datetime | None
    last_tx: datetime | None
    counts: SummaryCounts
    fees: FeeSummary
    assets: list[AssetSummary]
    top_counterparties: list[CounterpartyStat]
    risk_score: float
    anomaly_counts: dict[str, int]
    contract_stats: ContractStats
    active_period_days: int
    days_since_last_tx: int | None
    is_currently_active: bool
EOF

cat > backend/app/models/approvals.py << 'EOF'
from datetime import datetime
from pydantic import BaseModel


class ApprovalEvent(BaseModel):
    token_symbol: str | None = None
    token_address: str
    spender: str
    spender_label: str | None = None
    spender_category: str = "unknown"
    amount: str
    is_unlimited: bool
    tx_hash: str
    block_time: datetime
    active: bool


class ApprovalAnalysis(BaseModel):
    approvals: list[ApprovalEvent]
    unlimited_count: int
    unique_spenders: int
    unique_tokens: int
EOF

cat > backend/app/models/clusters.py << 'EOF'
from pydantic import BaseModel


class CounterpartyCluster(BaseModel):
    label: str
    category: str
    addresses: list[str]
    shared_evidence: str
    confidence: float
    total_volume: str
    tx_count: int


class ClusterAnalysis(BaseModel):
    clusters: list[CounterpartyCluster]
    total_addresses_clustered: int
EOF

cat > backend/app/models/activity.py << 'EOF'
from datetime import date
from pydantic import BaseModel


class ActivityPattern(BaseModel):
    active_days: int
    total_days: int
    max_burst_tx_per_day: int
    max_burst_date: date | None
    quiet_periods: list[tuple[date, date]]
    pattern: str


class ActivityPeriod(BaseModel):
    active_period_days: int
    days_since_last_tx: int | None
    is_currently_active: bool
EOF

cat > backend/app/models/gas.py << 'EOF'
from pydantic import BaseModel


class GasAnalysis(BaseModel):
    total_paid_wei: str
    avg_gas_price_gwei: float
    median_gas_price_gwei: float
    overpaid_wei: str
    most_expensive_tx: str | None
    most_expensive_fee_wei: str | None
    tx_count: int
EOF

cat > backend/app/models/failures.py << 'EOF'
from pydantic import BaseModel


class FailedTxSummary(BaseModel):
    count: int
    total_fee_wei: str
    recent_hashes: list[str]
    common_revert_reasons: list[str]
EOF

cat > backend/app/models/sanctions.py << 'EOF'
from datetime import datetime
from pydantic import BaseModel


class SanctionsMatch(BaseModel):
    address: str
    list_source: str
    first_interaction: datetime
    last_interaction: datetime
    total_volume: str
    asset: str
    tx_count: int


class SanctionsAnalysis(BaseModel):
    matches: list[SanctionsMatch]
    total_matches: int
    high_risk_tx_hashes: list[str]
EOF

cat > backend/app/models/report.py << 'EOF'
from datetime import datetime, timezone
from pydantic import BaseModel, Field

from app.models.transaction import Transaction
from app.models.trace import Trace
from app.models.log import LogEntry
from app.models.contract import ContractInfo
from app.models.anomaly import Anomaly
from app.models.flow import FlowGraph
from app.models.summary import Summary
from app.models.statistics import Statistics
from app.models.approvals import ApprovalAnalysis
from app.models.clusters import ClusterAnalysis
from app.models.activity import ActivityPattern
from app.models.gas import GasAnalysis
from app.models.failures import FailedTxSummary
from app.models.sanctions import SanctionsAnalysis


class ReportMeta(BaseModel):
    address: str
    chain: str
    depth: str
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    version: str = "1.0"


class AnalysisReport(BaseModel):
    meta: ReportMeta
    summary: Summary
    transactions: list[Transaction]
    traces: dict[str, list[Trace]]
    logs: dict[str, list[LogEntry]]
    contracts: dict[str, ContractInfo]
    anomalies: list[Anomaly]
    flow: FlowGraph
    statistics: Statistics
    approvals: ApprovalAnalysis
    clusters: ClusterAnalysis
    activity_pattern: ActivityPattern
    gas_analysis: GasAnalysis
    failures: FailedTxSummary
    sanctions: SanctionsAnalysis
EOF

cat > backend/app/models/__init__.py << 'EOF'
from app.models.transfer import Transfer
from app.models.trace import Trace
from app.models.log import LogEntry
from app.models.contract import ContractInfo
from app.models.anomaly import Anomaly
from app.models.activity import ActivityPattern, ActivityPeriod
from app.models.gas import GasAnalysis
from app.models.failures import FailedTxSummary
from app.models.sanctions import SanctionsAnalysis, SanctionsMatch
from app.models.approvals import ApprovalAnalysis, ApprovalEvent
from app.models.clusters import ClusterAnalysis, CounterpartyCluster

from app.models.flow import FlowGraph, FlowNode, FlowEdge
from app.models.transaction import Transaction, MethodInfo
from app.models.statistics import (
    Statistics, CounterpartyStat, TimelineBucket, AssetShare,
    MonthBucket, FeeBucket, HeatmapCell,
)
from app.models.summary import (
    Summary, SummaryCounts, FeeSummary, AssetSummary, ContractStats,
)

from app.models.report import AnalysisReport, ReportMeta

Trace.model_rebuild()
AnalysisReport.model_rebuild(_types_namespace={
    "Transaction": Transaction, "Trace": Trace, "LogEntry": LogEntry,
    "ContractInfo": ContractInfo, "Anomaly": Anomaly, "FlowGraph": FlowGraph,
    "Summary": Summary, "Statistics": Statistics,
    "ApprovalAnalysis": ApprovalAnalysis, "ClusterAnalysis": ClusterAnalysis,
    "ActivityPattern": ActivityPattern, "GasAnalysis": GasAnalysis,
    "FailedTxSummary": FailedTxSummary, "SanctionsAnalysis": SanctionsAnalysis,
})

__all__ = [
    "Transfer", "Trace", "LogEntry", "ContractInfo", "Anomaly",
    "ActivityPattern", "ActivityPeriod", "GasAnalysis", "FailedTxSummary",
    "SanctionsAnalysis", "SanctionsMatch", "ApprovalAnalysis", "ApprovalEvent",
    "ClusterAnalysis", "CounterpartyCluster",
    "FlowGraph", "FlowNode", "FlowEdge", "Transaction", "MethodInfo",
    "Statistics", "CounterpartyStat", "TimelineBucket", "AssetShare",
    "MonthBucket", "FeeBucket", "HeatmapCell",
    "Summary", "SummaryCounts", "FeeSummary", "AssetSummary", "ContractStats",
    "AnalysisReport", "ReportMeta",
]
EOF

echo "✓ models created"

# ─────────────────────────────────────────────────────────────────
# CONFIG + ENTRYPOINT
# ─────────────────────────────────────────────────────────────────

cat > backend/app/config.py << 'EOF'
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    etherscan_api_key: str = ""
    eth_rpc_url: str = ""
    dune_api_key: str = ""

    etherscan_rate_limit: int = 5
    max_flow_nodes: int = 200
    jobs_ttl_days: int = 30
    max_concurrent_jobs: int = 3
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
EOF

cat > backend/entrypoint.py << 'EOF'
import socket
import sys
from pathlib import Path

import uvicorn

BASE_DIR = Path(__file__).resolve().parent.parent
PORT_FILE = BASE_DIR / "data" / "port.txt"


def main() -> int:
    PORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        PORT_FILE.unlink()
    except FileNotFoundError:
        pass

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.listen(128)

    PORT_FILE.write_text(str(port), encoding="utf-8")

    config = uvicorn.Config("app.main:app", log_level="info", access_log=False)
    server = uvicorn.Server(config)
    try:
        server.run(sockets=[sock])
    finally:
        try:
            PORT_FILE.unlink()
        except FileNotFoundError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
EOF

echo "✓ config + entrypoint created"

# ─────────────────────────────────────────────────────────────────
# SOURCES
# ─────────────────────────────────────────────────────────────────

cat > backend/app/sources/base.py << 'EOF'
from abc import ABC, abstractmethod


class DataSource(ABC):
    chain: str

    @abstractmethod
    async def get_native_txs(self, address: str) -> list[dict]: ...
    @abstractmethod
    async def get_token_transfers(self, address: str) -> list[dict]: ...
    @abstractmethod
    async def get_internal_traces(self, tx_hash: str) -> list[dict]: ...
    @abstractmethod
    async def get_logs(self, tx_hash: str) -> list[dict]: ...
    @abstractmethod
    async def get_contract_abi(self, address: str) -> list[dict] | None: ...
    @abstractmethod
    async def get_contract_source(self, address: str) -> str | None: ...
    @abstractmethod
    async def aclose(self) -> None: ...
EOF

cat > backend/app/sources/etherscan.py << 'EOF'
import json
import logging
from pathlib import Path
from typing import Any

import httpx
import hishel
from aiolimiter import AsyncLimiter
from tenacity import (
    retry, stop_after_attempt, wait_exponential,
    retry_if_exception_type, before_sleep_log,
)

from app.sources.base import DataSource

logger = logging.getLogger(__name__)


class EtherscanRateLimit(Exception):
    pass


class EtherscanSource(DataSource):
    def __init__(self, chain: str, base_url: str, api_key: str, rate_limit: int):
        self.chain = chain
        self.base_url = base_url
        self.api_key = api_key
        self._limiter = AsyncLimiter(max_rate=rate_limit, time_period=1)
        self._clients: dict[str, httpx.AsyncClient] = {}

    async def _client(self, fresh: bool) -> httpx.AsyncClient:
        key = "fresh" if fresh else "immutable"
        if key in self._clients:
            return self._clients[key]

        cache_dir = Path("data/cache/cryptogrand")
        cache_dir.mkdir(parents=True, exist_ok=True)
        storage = self._make_storage(cache_dir, key)
        controller = hishel.Controller(
            ttl=300 if fresh else 86_400,
            stale_if_error=True,
        )
        transport = hishel.AsyncCacheTransport(
            transport=httpx.AsyncHTTPTransport(retries=3),
            storage=storage,
            controller=controller,
        )
        client = httpx.AsyncClient(transport=transport, timeout=30.0)
        self._clients[key] = client
        return client

    def _make_storage(self, cache_dir: Path, key: str):
        try:
            return hishel.AsyncSQLiteStorage(
                database_path=str(cache_dir / f"{key}.sqlite"),
                busy_timeout=5.0,
            )
        except (TypeError, ImportError, AttributeError) as e:
            logger.warning("SQLite storage unavailable (%s), using file storage", e)
            return hishel.AsyncFileStorage(directory=cache_dir / key)

    @retry(
        stop=stop_after_attempt(5),
        wait=wait_exponential(min=2, max=60),
        retry=retry_if_exception_type((EtherscanRateLimit, httpx.TimeoutException)),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    )
    async def _call(self, params: dict, fresh: bool = False) -> dict:
        async with self._limiter:
            client = await self._client(fresh)
            r = await client.get(self.base_url, params={**params, "apikey": self.api_key})
            if r.status_code in (429, 503):
                raise EtherscanRateLimit(f"HTTP {r.status_code}")
            if r.status_code >= 400:
                raise httpx.HTTPStatusError(f"HTTP {r.status_code}",
                                            request=r.request, response=r)
            data = r.json()

        if data.get("status") == "0":
            msg = str(data.get("result", "")).lower()
            if "rate limit" in msg:
                raise EtherscanRateLimit(msg)
            if any(s in msg for s in ("no transactions", "no records", "no data")):
                return {"status": "1", "result": []}
        return data

    async def _paginate(self, params: dict) -> list[dict]:
        results: list[dict] = []
        start_block = 0
        while True:
            data = await self._call({
                **params, "startblock": start_block, "endblock": 99_999_999,
                "page": 1, "offset": 10_000,
            }, fresh=True)
            batch = data.get("result", [])
            if not isinstance(batch, list) or not batch:
                break
            results.extend(batch)
            if len(batch) < 10_000:
                break
            start_block = int(batch[-1]["blockNumber"]) + 1
        return results

    async def get_native_txs(self, address: str) -> list[dict]:
        return await self._paginate({
            "module": "account", "action": "txlist",
            "address": address, "sort": "asc",
        })

    async def get_token_transfers(self, address: str) -> list[dict]:
        return await self._paginate({
            "module": "account", "action": "tokentx",
            "address": address, "sort": "asc",
        })

    async def get_internal_traces(self, tx_hash: str) -> list[dict]:
        data = await self._call({
            "module": "account", "action": "txlistinternal", "txhash": tx_hash,
        })
        r = data.get("result", [])
        return r if isinstance(r, list) else []

    async def get_logs(self, tx_hash: str) -> list[dict]:
        data = await self._call({
            "module": "logs", "action": "getLogs", "txhash": tx_hash,
        })
        r = data.get("result", [])
        return r if isinstance(r, list) else []

    async def get_contract_abi(self, address: str) -> list[dict] | None:
        data = await self._call({
            "module": "contract", "action": "getabi", "address": address,
        })
        if data.get("status") == "0":
            return None
        try:
            return json.loads(data["result"])
        except (TypeError, json.JSONDecodeError, KeyError):
            return None

    async def get_contract_source(self, address: str) -> str | None:
        data = await self._call({
            "module": "contract", "action": "getsourcecode", "address": address,
        })
        r = data.get("result")
        if isinstance(r, list) and r:
            src = r[0].get("SourceCode")
            if not src or "not verified" in src.lower():
                return None
            return src
        return None

    async def aclose(self) -> None:
        for c in self._clients.values():
            await c.aclose()
        self._clients.clear()
EOF

cat > backend/app/sources/registry.py << 'EOF'
from functools import lru_cache
from app.config import get_settings
from app.sources.etherscan import EtherscanSource

_CHAINS = {
    "ethereum": "https://api.etherscan.io/api",
    "polygon":  "https://api.polygonscan.com/api",
    "arbitrum": "https://api.arbiscan.io/api",
    "optimism": "https://api-optimistic.etherscan.io/api",
    "base":     "https://api.basescan.org/api",
}


@lru_cache(maxsize=8)
def get_source(chain: str) -> EtherscanSource:
    if chain not in _CHAINS:
        raise ValueError(f"Unsupported chain: {chain}")
    s = get_settings()
    return EtherscanSource(
        chain=chain,
        base_url=_CHAINS[chain],
        api_key=s.etherscan_api_key,
        rate_limit=s.etherscan_rate_limit,
    )


def reset_source() -> None:
    get_source.cache_clear()
EOF

cat > backend/app/sources/rpc.py << 'EOF'
import asyncio
from typing import Any
from web3 import Web3


class RpcSource:
    def __init__(self, rpc_url: str):
        self._w3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": 30}))

    async def debug_trace_transaction(self, tx_hash: str) -> dict[str, Any]:
        return await asyncio.to_thread(
            self._w3.provider.make_request,
            "debug_traceTransaction",
            [tx_hash, {"tracer": "callTracer"}],
        )

    async def aclose(self) -> None:
        pass
EOF

echo "✓ sources created"

# ─────────────────────────────────────────────────────────────────
# COLLECTORS
# ─────────────────────────────────────────────────────────────────

cat > backend/app/collectors/transactions.py << 'EOF'
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
from web3 import Web3

from app.models.transaction import Transaction
from app.models.transfer import Transfer
from app.sources.base import DataSource


def _direction(wallet: str, from_addr: str, to_addr: str) -> str:
    w = wallet.lower()
    f, t = from_addr.lower(), to_addr.lower()
    if f == t == w:
        return "self"
    if f == w:
        return "out"
    if t == w:
        return "in"
    return "out"


async def collect_transactions(address: str, source: DataSource) -> list[Transaction]:
    checksum = Web3.to_checksum_address(address)
    native_txs = await source.get_native_txs(checksum)
    token_transfers = await source.get_token_transfers(checksum)

    transfers_by_tx: dict[str, list[dict]] = defaultdict(list)
    for tt in token_transfers:
        transfers_by_tx[tt["hash"].lower()].append(tt)

    out: list[Transaction] = []
    for raw in native_txs:
        tx_hash = raw["hash"].lower()
        block_time = datetime.fromtimestamp(int(raw["timeStamp"]), tz=timezone.utc)
        gas_used = int(raw["gasUsed"])
        gas_price = int(raw["gasPrice"])
        fee_wei = str(gas_used * gas_price)
        status = "success" if raw.get("isError", "0") == "0" else "failed"
        from_cs = Web3.to_checksum_address(raw["from"])
        to_cs = Web3.to_checksum_address(raw["to"]) if raw.get("to") else None
        wallet_paid = raw["from"].lower() == checksum.lower()

        tx_transfers: list[Transfer] = []

        if status == "success" and int(raw.get("value", "0")) > 0 and to_cs:
            tx_transfers.append(Transfer(
                transfer_id=f"{tx_hash}:native",
                tx_hash=tx_hash, block_number=int(raw["blockNumber"]),
                block_time=block_time,
                from_addr=from_cs, to_addr=to_cs,
                direction=_direction(checksum, from_cs, to_cs),
                asset_type="native", asset_symbol="ETH", asset_address=None,
                amount_raw=raw["value"],
                amount=Decimal(raw["value"]) / Decimal(10**18),
                decimals=18,
                fee_wei=fee_wei if wallet_paid else None,
                fee_paid_by_target=wallet_paid,
                gas_used=gas_used, gas_price_wei=str(gas_price),
                tx_status=status,
                is_contract_call=bool(raw.get("input", "0x") != "0x"),
            ))

        for tt in transfers_by_tx.get(tx_hash, []):
            decimals = int(tt.get("tokenDecimal", 18))
            tt_from = Web3.to_checksum_address(tt["from"])
            tt_to = Web3.to_checksum_address(tt["to"])
            tx_transfers.append(Transfer(
                transfer_id=f"{tx_hash}:{tt.get('logIndex', '0')}",
                tx_hash=tx_hash, block_number=int(tt["blockNumber"]),
                block_time=block_time,
                from_addr=tt_from, to_addr=tt_to,
                direction=_direction(checksum, tt_from, tt_to),
                asset_type="erc20",
                asset_symbol=tt.get("tokenSymbol"),
                asset_address=Web3.to_checksum_address(tt["contractAddress"]),
                amount_raw=tt["value"],
                amount=Decimal(tt["value"]) / Decimal(10**decimals),
                decimals=decimals,
                fee_wei=fee_wei if wallet_paid else None,
                fee_paid_by_target=wallet_paid,
                gas_used=gas_used, gas_price_wei=str(gas_price),
                tx_status=status,
                is_contract_call=True,
            ))

        dirs = {t.direction for t in tx_transfers}
        if len(dirs) > 1:
            tx_direction = "mixed"
        elif dirs == {"self"}:
            tx_direction = "self"
        elif dirs:
            tx_direction = next(iter(dirs))
        else:
            tx_direction = "self"

        inp = raw.get("input", "0x") or "0x"
        is_call = inp != "0x" and len(inp) > 2
        is_creation = to_cs is None and is_call
        input_hash = hashlib.sha256(inp.encode()).hexdigest() if inp != "0x" else ""

        out.append(Transaction(
            tx_hash=tx_hash,
            block_number=int(raw["blockNumber"]),
            block_time=block_time,
            from_addr=from_cs, to_addr=to_cs,
            value_wei=raw["value"],
            input=inp if not is_creation else inp[:102],
            input_preview=inp[:102],
            input_hash=input_hash,
            gas_used=gas_used, gas_price_wei=str(gas_price), fee_wei=fee_wei,
            status=status, is_contract_call=is_call,
            is_contract_creation=is_creation,
            method=None, transfers=tx_transfers,
            direction=tx_direction,
        ))

    return out
EOF

cat > backend/app/collectors/traces.py << 'EOF'
from web3 import Web3
from app.models.trace import Trace
from app.sources.base import DataSource


async def collect_traces(tx_hash: str, source: DataSource) -> list[Trace]:
    flat = await source.get_internal_traces(tx_hash)
    return build_trace_tree(flat)


def build_trace_tree(flat: list[dict]) -> list[Trace]:
    by_id: dict[str, Trace] = {}
    for t in flat:
        trace_id = t["traceId"]
        depth = len(trace_id.split("_")) - 1
        inp = t.get("input") or ""
        selector = inp[:10] if inp.startswith("0x") and len(inp) >= 10 else None

        raw_type = (t.get("callType") or t.get("type") or "call").lower()
        mapping = {
            "call": "CALL", "delegatecall": "DELEGATECALL",
            "staticcall": "STATICCALL", "create": "CREATE",
            "create2": "CREATE2", "suicide": "SELFDESTRUCT",
        }
        try:
            from_cs = Web3.to_checksum_address(t["from"])
        except (ValueError, KeyError, TypeError):
            continue

        raw_to = t.get("to")
        if raw_to:
            try:
                to_cs = Web3.to_checksum_address(raw_to)
            except (ValueError, TypeError):
                continue
        else:
            to_cs = ""

        by_id[trace_id] = Trace(
            tx_hash=t["hash"],
            trace_id=trace_id, depth=depth,
            from_addr=from_cs, to_addr=to_cs,
            call_type=mapping.get(raw_type, "CALL"),
            value_wei=t.get("value", "0"),
            gas=int(t.get("gas", 0) or 0),
            error=t.get("errCode") or None,
            input_selector=selector,
            children=[],
        )

    roots: list[Trace] = []
    for trace_id, node in by_id.items():
        parts = trace_id.split("_")
        if len(parts) == 1:
            roots.append(node)
        else:
            parent = by_id.get("_".join(parts[:-1]))
            if parent is not None:
                parent.children.append(node)
            else:
                roots.append(node)

    def _sort(node: Trace) -> None:
        node.children.sort(key=lambda c: c.trace_id)
        for c in node.children:
            _sort(c)

    for r in roots:
        _sort(r)
    roots.sort(key=lambda r: r.trace_id)
    return roots
EOF

cat > backend/app/collectors/logs.py << 'EOF'
from web3 import Web3
from app.models.log import LogEntry
from app.sources.base import DataSource


def _parse_index(li) -> int:
    if isinstance(li, int):
        return li
    s = str(li).strip()
    return int(s, 16) if s.startswith("0x") else int(s)


async def collect_logs(tx_hash: str, source: DataSource) -> list[LogEntry]:
    raw_logs = await source.get_logs(tx_hash)
    out: list[LogEntry] = []
    for raw in raw_logs:
        try:
            addr = Web3.to_checksum_address(raw["address"])
        except (ValueError, KeyError):
            addr = raw.get("address", "")
        topics = raw.get("topics", []) or []
        out.append(LogEntry(
            tx_hash=raw["transactionHash"].lower(),
            log_index=_parse_index(raw["logIndex"]),
            address=addr,
            topics=topics,
            data=raw.get("data", "0x"),
            event_name=None, decoded=False, args=None,
        ))
    out.sort(key=lambda l: l.log_index)
    return out
EOF

cat > backend/app/collectors/contracts.py << 'EOF'
import asyncio
from app.models.contract import ContractInfo
from app.models.transaction import Transaction
from app.sources.base import DataSource

_EXPLORERS = {
    "ethereum": "etherscan.io",
    "polygon": "polygonscan.com",
    "arbitrum": "arbiscan.io",
    "optimism": "optimistic.etherscan.io",
    "base": "basescan.org",
}


async def collect_contracts(
    txs: list[Transaction], source: DataSource, chain: str,
) -> dict[str, ContractInfo]:
    addrs = {tx.to_addr for tx in txs if tx.to_addr}
    if not addrs:
        return {}
    sem = asyncio.Semaphore(10)
    explorer = _EXPLORERS.get(chain, "etherscan.io")

    async def fetch(addr: str):
        async with sem:
            abi = await source.get_contract_abi(addr)
            src = await source.get_contract_source(addr) if abi else None
            return addr, ContractInfo(
                address=addr, abi=abi, verified=bool(abi),
                source_url=f"https://{explorer}/address/{addr}#code" if abi else None,
                source_code_available=src is not None,
            )

    results = await asyncio.gather(*(fetch(a) for a in addrs), return_exceptions=True)
    out: dict[str, ContractInfo] = {}
    for r in results:
        if isinstance(r, Exception):
            continue
        addr, info = r
        out[addr] = info
    return out
EOF

echo "✓ collectors created"

# ─────────────────────────────────────────────────────────────────
# DECODERS
# ─────────────────────────────────────────────────────────────────

cat > backend/app/decoders/abi_registry.py << 'EOF'
import csv
from functools import lru_cache
from pathlib import Path
import httpx

CSV_PATH = Path(__file__).resolve().parent.parent.parent / "config" / "selectors.csv"


@lru_cache
def _local() -> dict[str, str]:
    if not CSV_PATH.exists():
        return {}
    out: dict[str, str] = {}
    with CSV_PATH.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out[row["hex_signature"].lower()] = row["text_signature"]
    return out


async def lookup_selector(selector: str) -> str | None:
    local = _local()
    if selector in local:
        return local[selector]
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(
                f"https://www.4byte.directory/api/v1/signatures/?hex_signature={selector}"
            )
            if r.status_code == 200:
                results = r.json().get("results", [])
                if results:
                    return results[0].get("text_signature")
    except Exception:
        pass
    return None
EOF

cat > backend/app/decoders/calldata.py << 'EOF'
from decimal import Decimal
from typing import Any
from web3 import Web3

from app.decoders.abi_registry import lookup_selector
from app.models.transaction import MethodInfo

_w3 = Web3()
_abi_id_cache: dict[int, object] = {}


def _serialize(v: Any) -> Any:
    if isinstance(v, bool):
        return v
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, bytes):
        return "0x" + v.hex()
    if isinstance(v, int):
        return str(v)
    if isinstance(v, (list, tuple)):
        return [_serialize(x) for x in v]
    if isinstance(v, dict):
        return {k: _serialize(x) for k, x in v.items()}
    return v


def _get_contract(abi: list[dict]):
    key = id(abi)
    if key not in _abi_id_cache:
        _abi_id_cache[key] = _w3.eth.contract(abi=abi)
    return _abi_id_cache[key]


async def decode_calldata(input_hex: str, abi: list[dict] | None) -> MethodInfo:
    selector = (
        input_hex[:10]
        if input_hex and input_hex.startswith("0x") and len(input_hex) >= 10
        else ""
    )
    if not abi:
        name = await lookup_selector(selector) if selector else None
        return MethodInfo(selector=selector, name=name, decoded=False, args=None)
    try:
        contract = _get_contract(abi)
        func, args = contract.decode_function_input(input_hex)
        return MethodInfo(
            selector=selector, name=func.fn_name, decoded=True,
            args={k: _serialize(v) for k, v in args.items()},
        )
    except Exception:
        name = await lookup_selector(selector) if selector else None
        return MethodInfo(selector=selector, name=name, decoded=False, args=None)
EOF

cat > backend/app/decoders/logs.py << 'EOF'
from web3 import Web3
from web3._utils.events import event_abi_to_log_topic

from app.models.contract import ContractInfo
from app.models.log import LogEntry

_w3 = Web3()
_topic_index_cache: dict[str, dict[str, str]] = {}
_contract_obj_cache: dict[str, object] = {}


def _build_topic_index(abi: list[dict]) -> dict[str, str]:
    idx: dict[str, str] = {}
    for item in abi:
        if item.get("type") != "event":
            continue
        topic_hex = "0x" + event_abi_to_log_topic(item).hex()
        idx[topic_hex.lower()] = item["name"]
    return idx


def _get_topic_index(contract: ContractInfo) -> dict[str, str]:
    key = contract.address.lower()
    if key not in _topic_index_cache:
        _topic_index_cache[key] = _build_topic_index(contract.abi or [])
    return _topic_index_cache[key]


def _get_contract_obj(contract: ContractInfo):
    key = contract.address.lower()
    if key not in _contract_obj_cache:
        _contract_obj_cache[key] = _w3.eth.contract(
            address=contract.address, abi=contract.abi,
        )
    return _contract_obj_cache[key]


def _serialize_arg(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, bytes):
        return "0x" + v.hex()
    if isinstance(v, int):
        return str(v)
    if isinstance(v, (list, tuple)):
        return [_serialize_arg(x) for x in v]
    if isinstance(v, dict):
        return {k: _serialize_arg(x) for k, x in v.items()}
    return str(v)


def decode_logs(
    logs: list[LogEntry], contracts: dict[str, ContractInfo],
) -> list[LogEntry]:
    for log in logs:
        if not log.topics:
            log.decoded = False
            continue
        contract = contracts.get(log.address)
        if not contract or not contract.abi:
            log.decoded = False
            continue
        idx = _get_topic_index(contract)
        name = idx.get(log.topics[0].lower())
        if not name:
            log.decoded = False
            continue
        try:
            c = _get_contract_obj(contract)
            event_factory = getattr(c.events, name)()
            decoded = event_factory.process_log(
                {"topics": log.topics, "data": log.data}
            )
            log.event_name = decoded.event
            log.args = {k: _serialize_arg(v) for k, v in decoded.args.items()}
            log.decoded = True
        except Exception:
            log.decoded = False
    return logs
EOF

echo "✓ decoders created"

# ─────────────────────────────────────────────────────────────────
# ANALYZERS (config_loader + 12 analyzers)
# ─────────────────────────────────────────────────────────────────

cat > backend/app/analyzers/config_loader.py << 'EOF'
import csv
from functools import lru_cache
from pathlib import Path

import yaml

CONFIG_DIR = Path(__file__).resolve().parent.parent.parent / "config"
ANOMALIES_YAML = CONFIG_DIR / "anomalies.yaml"
SANCTIONS_CSV = CONFIG_DIR / "sanctioned_addresses.csv"
COUNTERPARTIES_CSV = CONFIG_DIR / "counterparties.csv"


@lru_cache
def get_anomaly_rules() -> dict:
    if not ANOMALIES_YAML.exists():
        return {}
    return yaml.safe_load(ANOMALIES_YAML.read_text(encoding="utf-8")) or {}


@lru_cache
def get_sanctioned_addresses() -> set[str]:
    if not SANCTIONS_CSV.exists():
        return set()
    out: set[str] = set()
    with SANCTIONS_CSV.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out.add(row["address"].lower())
    return out


@lru_cache
def get_counterparties_registry() -> dict[str, tuple[str, str]]:
    if not COUNTERPARTIES_CSV.exists():
        return {}
    out: dict[str, tuple[str, str]] = {}
    with COUNTERPARTIES_CSV.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out[row["address"].lower()] = (row["label"], row["category"])
    return out
EOF

cat > backend/app/analyzers/anomalies.py << 'EOF'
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
EOF

cat > backend/app/analyzers/flow.py << 'EOF'
from collections import defaultdict
from datetime import datetime
from decimal import Decimal

from app.config import get_settings
from app.models.flow import FlowGraph, FlowNode, FlowEdge
from app.models.transaction import Transaction


def build_flow_graph(txs: list[Transaction], address: str) -> FlowGraph:
    settings = get_settings()
    max_nodes = settings.max_flow_nodes

    volumes: dict[str, Decimal] = defaultdict(lambda: Decimal(0))
    tx_counts: dict[str, int] = defaultdict(int)
    in_counts: dict[str, int] = defaultdict(int)
    out_counts: dict[str, int] = defaultdict(int)
    first_seen: dict[str, datetime] = {}
    last_seen: dict[str, datetime] = {}

    for tx in txs:
        for tr in tx.transfers:
            if tr.tx_status != "success":
                continue
            if tr.direction == "self":
                continue
            cp = tr.to_addr if tr.direction == "out" else tr.from_addr
            volumes[cp] += tr.amount
            tx_counts[cp] += 1
            if tr.direction == "out":
                out_counts[cp] += 1
            else:
                in_counts[cp] += 1
            t = tx.block_time
            first_seen[cp] = min(first_seen[cp], t) if cp in first_seen else t
            last_seen[cp] = max(last_seen[cp], t) if cp in last_seen else t

    sorted_cp = sorted(volumes.items(), key=lambda x: -x[1])

    target_in = sum(1 for tx in txs for tr in tx.transfers
                    if tr.tx_status == "success" and tr.direction == "in")
    target_out = sum(1 for tx in txs for tr in tx.transfers
                     if tr.tx_status == "success" and tr.direction == "out")

    nodes: list[FlowNode] = [
        FlowNode(
            id=address, label=address[:10] + "…", category="target",
            volume=Decimal(0), tx_count=len(txs),
            in_count=target_in, out_count=target_out,
        )
    ]

    kept = 0
    for cp, vol in sorted_cp:
        if kept >= max_nodes:
            break
        if cp.lower() == address.lower():
            continue
        nodes.append(FlowNode(
            id=cp, label=cp[:10] + "…", category="unknown",
            volume=vol, tx_count=tx_counts[cp],
            in_count=in_counts[cp], out_count=out_counts[cp],
            first_seen=first_seen.get(cp), last_seen=last_seen.get(cp),
        ))
        kept += 1

    rest = [(cp, v) for cp, v in sorted_cp[kept:] if cp.lower() != address.lower()]
    if rest:
        nodes.append(FlowNode(
            id="__other__",
            label=f"Other ({len(rest)} addresses)",
            category="aggregated",
            volume=sum((v for _, v in rest), Decimal(0)),
            tx_count=sum(tx_counts[cp] for cp, _ in rest),
        ))

    node_ids = {n.id for n in nodes}
    edge_agg: dict[tuple[str, str, str], FlowEdge] = {}
    for tx in txs:
        for tr in tx.transfers:
            if tr.tx_status != "success":
                continue
            src = tr.from_addr if tr.from_addr in node_ids else "__other__"
            dst = tr.to_addr if tr.to_addr in node_ids else "__other__"
            if src == dst == "__other__":
                continue
            asset = tr.asset_symbol or tr.asset_type
            key = (src, dst, asset)
            if key in edge_agg:
                edge_agg[key].amount += tr.amount
                edge_agg[key].tx_hashes.append(tx.tx_hash)
            else:
                edge_agg[key] = FlowEdge(
                    source=src, target=dst, asset=asset,
                    amount=tr.amount, tx_hashes=[tx.tx_hash],
                )

    return FlowGraph(nodes=nodes, edges=list(edge_agg.values()))
EOF

cat > backend/app/analyzers/metrics.py << 'EOF'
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
EOF

cat > backend/app/analyzers/counterparties.py << 'EOF'
from app.analyzers.config_loader import get_counterparties_registry
from app.models.flow import FlowGraph
from app.models.statistics import Statistics


def enrich_analysis(
    flow: FlowGraph, statistics: Statistics,
) -> tuple[FlowGraph, Statistics]:
    reg = get_counterparties_registry()
    for node in flow.nodes:
        if node.id == "__other__":
            continue
        info = reg.get(node.id.lower())
        if info:
            node.label, node.category = info
    for cp in statistics.top_counterparties:
        info = reg.get(cp.address.lower())
        if info:
            cp.label, cp.category = info
    return flow, statistics
EOF

cat > backend/app/analyzers/summary.py << 'EOF'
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
EOF

cat > backend/app/analyzers/approvals.py << 'EOF'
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
EOF

cat > backend/app/analyzers/clusters.py << 'EOF'
import re
from collections import defaultdict
from decimal import Decimal

from app.analyzers.config_loader import get_counterparties_registry
from app.models.clusters import ClusterAnalysis, CounterpartyCluster
from app.models.transaction import Transaction


def _label_prefix(label: str) -> str:
    return re.sub(r"\s+\d+$", "", label).strip()


def analyze_clusters(txs: list[Transaction], address: str) -> ClusterAnalysis:
    reg = get_counterparties_registry()
    wallet = address.lower()

    by_prefix: dict[str, list[str]] = defaultdict(list)
    volumes: dict[str, Decimal] = defaultdict(lambda: Decimal(0))
    tx_counts: dict[str, int] = defaultdict(int)

    for tx in txs:
        for tr in tx.transfers:
            if tr.tx_status != "success":
                continue
            cp = tr.to_addr if tr.direction == "out" else tr.from_addr
            if cp.lower() == wallet:
                continue
            volumes[cp] += tr.amount
            tx_counts[cp] += 1
            info = reg.get(cp.lower())
            if info:
                prefix = _label_prefix(info[0])
                by_prefix[prefix].append(cp)

    clusters: list[CounterpartyCluster] = []
    for prefix, addrs in by_prefix.items():
        unique = list(set(addrs))
        if len(unique) < 2:
            continue
        info = reg.get(unique[0].lower())
        category = info[1] if info else "unknown"
        clusters.append(CounterpartyCluster(
            label=prefix, category=category, addresses=unique,
            shared_evidence="label_prefix_match",
            confidence=0.85 if category == "exchange" else 0.6,
            total_volume=str(sum(volumes[a] for a in unique)),
            tx_count=sum(tx_counts[a] for a in unique),
        ))

    clusters.sort(key=lambda c: -c.tx_count)
    return ClusterAnalysis(
        clusters=clusters,
        total_addresses_clustered=sum(len(c.addresses) for c in clusters),
    )
EOF

cat > backend/app/analyzers/activity.py << 'EOF'
from collections import defaultdict
from datetime import date, datetime, timezone

from app.models.activity import ActivityPattern, ActivityPeriod
from app.models.transaction import Transaction


def analyze_activity(txs: list[Transaction]) -> ActivityPattern:
    if not txs:
        return ActivityPattern(
            active_days=0, total_days=0, max_burst_tx_per_day=0,
            max_burst_date=None, quiet_periods=[], pattern="inactive",
        )

    by_day: dict[date, int] = defaultdict(int)
    for tx in txs:
        by_day[tx.block_time.date()] += 1

    days = sorted(by_day.keys())
    total_days = (days[-1] - days[0]).days + 1
    active_days = len(days)

    max_tx = max(by_day.values())
    max_date = max(by_day, key=by_day.get)

    quiet: list[tuple[date, date]] = []
    for i in range(1, len(days)):
        gap = (days[i] - days[i-1]).days
        if gap >= 30:
            quiet.append((days[i-1], days[i]))

    density = active_days / total_days if total_days > 0 else 0
    if density > 0.7:
        pattern = "steady"
    elif max_tx > (sum(by_day.values()) / active_days) * 3:
        pattern = "burst"
    elif active_days < 10:
        pattern = "sparse"
    else:
        pattern = "steady"

    return ActivityPattern(
        active_days=active_days, total_days=total_days,
        max_burst_tx_per_day=max_tx, max_burst_date=max_date,
        quiet_periods=quiet, pattern=pattern,
    )


def analyze_activity_period(txs: list[Transaction]) -> ActivityPeriod:
    if not txs:
        return ActivityPeriod(
            active_period_days=0, days_since_last_tx=None,
            is_currently_active=False,
        )
    first = min(t.block_time for t in txs)
    last = max(t.block_time for t in txs)
    now = datetime.now(timezone.utc)
    days_since = max(0, (now - last).days)
    return ActivityPeriod(
        active_period_days=max(0, (last - first).days),
        days_since_last_tx=days_since,
        is_currently_active=days_since < 30,
    )
EOF

cat > backend/app/analyzers/gas.py << 'EOF'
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
EOF

cat > backend/app/analyzers/failures.py << 'EOF'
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
EOF

cat > backend/app/analyzers/sanctions.py << 'EOF'
from collections import defaultdict
from decimal import Decimal

from app.analyzers.config_loader import get_sanctioned_addresses
from app.models.sanctions import SanctionsAnalysis, SanctionsMatch
from app.models.transaction import Transaction


def analyze_sanctions(txs: list[Transaction], address: str) -> SanctionsAnalysis:
    banned = get_sanctioned_addresses()
    if not banned:
        return SanctionsAnalysis(matches=[], total_matches=0, high_risk_tx_hashes=[])

    by_addr: dict[str, dict] = defaultdict(lambda: {
        "first": None, "last": None, "volume": Decimal(0),
        "assets": set(), "txs": set(),
    })

    for tx in txs:
        for tr in tx.transfers:
            if tr.tx_status != "success":
                continue
            for cand in (tr.from_addr, tr.to_addr):
                if cand.lower() in banned:
                    d = by_addr[cand]
                    if d["first"] is None or tx.block_time < d["first"]:
                        d["first"] = tx.block_time
                    if d["last"] is None or tx.block_time > d["last"]:
                        d["last"] = tx.block_time
                    d["volume"] += tr.amount
                    d["assets"].add(tr.asset_symbol or tr.asset_type)
                    d["txs"].add(tx.tx_hash)

    matches: list[SanctionsMatch] = []
    high_risk: list[str] = []
    for addr, info in by_addr.items():
        asset = sorted(info["assets"])[0] if info["assets"] else "unknown"
        matches.append(SanctionsMatch(
            address=addr, list_source="OFAC SDN",
            first_interaction=info["first"],
            last_interaction=info["last"],
            total_volume=str(info["volume"]), asset=asset,
            tx_count=len(info["txs"]),
        ))
        high_risk.extend(info["txs"])

    return SanctionsAnalysis(
        matches=matches,
        total_matches=len(matches),
        high_risk_tx_hashes=list(dict.fromkeys(high_risk)),
    )
EOF

cat > backend/app/analyzers/chain_detect.py << 'EOF'
import asyncio
import logging
from collections import OrderedDict
from datetime import datetime, timedelta, timezone

import httpx
from pydantic import BaseModel

from app.sources.registry import get_source

logger = logging.getLogger(__name__)
SUPPORTED_CHAINS = ["ethereum", "polygon", "arbitrum", "optimism", "base"]

_MAX_CACHE_SIZE = 500
_CACHE_TTL = timedelta(minutes=5)
_detect_cache: "OrderedDict[str, tuple[ChainDetectResponse, datetime]]" = OrderedDict()


class ChainActivity(BaseModel):
    chain: str
    native_tx_count: int
    token_tx_count: int
    has_activity: bool


class ChainDetectResponse(BaseModel):
    address: str
    chains: list[ChainActivity]
    recommended: str | None
    detection_time_ms: int


def _cache_put(address: str, response, ts: datetime) -> None:
    key = address.lower()
    if key in _detect_cache:
        _detect_cache.move_to_end(key)
    _detect_cache[key] = (response, ts)
    while len(_detect_cache) > _MAX_CACHE_SIZE:
        _detect_cache.popitem(last=False)


async def _probe_chain(chain: str, address: str) -> ChainActivity:
    try:
        source = get_source(chain)
        async with source._limiter:
            client = await source._client(fresh=True)
            r = await client.get(
                source.base_url,
                params={
                    "module": "account", "action": "txlist",
                    "address": address, "sort": "desc",
                    "page": 1, "offset": 10, "apikey": source.api_key,
                },
                timeout=10.0,
            )
            if r.status_code >= 400:
                return ChainActivity(chain=chain, native_tx_count=0,
                                     token_tx_count=0, has_activity=False)
            data = r.json()

        result = data.get("result", [])
        native_count = len(result) if isinstance(result, list) else 0
        token_count = 0

        if native_count == 0 and isinstance(result, list):
            async with source._limiter:
                r2 = await client.get(
                    source.base_url,
                    params={
                        "module": "account", "action": "tokentx",
                        "address": address, "sort": "desc",
                        "page": 1, "offset": 10, "apikey": source.api_key,
                    },
                    timeout=10.0,
                )
                if r2.status_code < 400:
                    data2 = r2.json()
                    t = data2.get("result", [])
                    token_count = len(t) if isinstance(t, list) else 0

        return ChainActivity(
            chain=chain, native_tx_count=native_count,
            token_tx_count=token_count,
            has_activity=(native_count > 0 or token_count > 0),
        )
    except Exception as e:
        logger.warning("probe failed for %s: %s", chain, e)
        return ChainActivity(chain=chain, native_tx_count=0,
                             token_tx_count=0, has_activity=False)


async def detect_chain(address: str) -> ChainDetectResponse:
    start = datetime.now(timezone.utc)
    key = address.lower()
    cached = _detect_cache.get(key)
    if cached and (start - cached[1]) < _CACHE_TTL:
        _detect_cache.move_to_end(key)
        return cached[0]

    sem = asyncio.Semaphore(5)

    async def bounded(chain: str):
        async with sem:
            return await _probe_chain(chain, address)

    results = await asyncio.gather(*(bounded(c) for c in SUPPORTED_CHAINS),
                                    return_exceptions=True)
    valid = [r for r in results if isinstance(r, ChainActivity)]

    with_activity = [r for r in valid if r.has_activity]
    if len(with_activity) == 1:
        recommended = with_activity[0].chain
    elif len(with_activity) > 1:
        best = max(with_activity,
                   key=lambda r: r.native_tx_count + r.token_tx_count)
        recommended = best.chain
    else:
        recommended = "ethereum"

    elapsed = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)
    response = ChainDetectResponse(
        address=address, chains=valid,
        recommended=recommended, detection_time_ms=elapsed,
    )
    _cache_put(address, response, start)
    return response
EOF

echo "✓ analyzers created"

# ─────────────────────────────────────────────────────────────────
# REPORTERS
# ─────────────────────────────────────────────────────────────────

cat > backend/app/reporters/split_writer.py << 'EOF'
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
EOF

cat > backend/app/reporters/merge_json.py << 'EOF'
from pathlib import Path
import aiofiles
import orjson

_SMALL_JSON_FIELDS = [
    ("meta",             "meta.json"),
    ("summary",          "summary.json"),
    ("statistics",       "statistics.json"),
    ("flow",             "flow.json"),
    ("anomalies",        "anomalies.json"),
    ("contracts",        "contracts.json"),
    ("approvals",        "approvals.json"),
    ("clusters",         "clusters.json"),
    ("activity_pattern", "activity_pattern.json"),
    ("gas_analysis",     "gas.json"),
    ("failures",         "failures.json"),
    ("sanctions",        "sanctions.json"),
]


async def merge_to_file(job_dir: Path, out: Path) -> Path:
    tmp = out.with_suffix(".json.tmp")
    async with aiofiles.open(tmp, "wb") as f:
        await f.write(b"{")
        for i, (key, filename) in enumerate(_SMALL_JSON_FIELDS):
            if i > 0:
                await f.write(b",")
            await f.write(orjson.dumps(key))
            await f.write(b":")
            await f.write((job_dir / filename).read_bytes())
        await f.write(b',"transactions":[')
        first = True
        async with aiofiles.open(job_dir / "transactions.jsonl", "rb") as tj:
            async for line in tj:
                line = line.strip()
                if not line:
                    continue
                if not first:
                    await f.write(b",")
                first = False
                await f.write(line)
        await f.write(b"]")
        await f.write(b',"traces":{')
        first = True
        async with aiofiles.open(job_dir / "traces.jsonl", "rb") as trj:
            async for line in trj:
                line = line.strip()
                if not line:
                    continue
                obj = orjson.loads(line)
                if not first:
                    await f.write(b",")
                first = False
                await f.write(orjson.dumps(obj["tx_hash"]))
                await f.write(b":")
                await f.write(orjson.dumps(obj["traces"]))
        await f.write(b"}")
        await f.write(b',"logs":{')
        first = True
        async with aiofiles.open(job_dir / "logs.jsonl", "rb") as lj:
            async for line in lj:
                line = line.strip()
                if not line:
                    continue
                obj = orjson.loads(line)
                if not first:
                    await f.write(b",")
                first = False
                await f.write(orjson.dumps(obj["tx_hash"]))
                await f.write(b":")
                await f.write(orjson.dumps(obj["logs"]))
        await f.write(b"}")
        await f.write(b"}")
    tmp.replace(out)
    return out


async def merge_to_dict(job_dir: Path) -> dict:
    out: dict = {}
    for key, filename in _SMALL_JSON_FIELDS:
        out[key] = orjson.loads((job_dir / filename).read_bytes())
    txs = []
    async with aiofiles.open(job_dir / "transactions.jsonl", "rb") as f:
        async for line in f:
            if line.strip():
                txs.append(orjson.loads(line))
    out["transactions"] = txs
    traces = {}
    async with aiofiles.open(job_dir / "traces.jsonl", "rb") as f:
        async for line in f:
            if line.strip():
                obj = orjson.loads(line)
                traces[obj["tx_hash"]] = obj["traces"]
    out["traces"] = traces
    logs = {}
    async with aiofiles.open(job_dir / "logs.jsonl", "rb") as f:
        async for line in f:
            if line.strip():
                obj = orjson.loads(line)
                logs[obj["tx_hash"]] = obj["logs"]
    out["logs"] = logs
    return out
EOF

cat > backend/app/reporters/index_builder.py << 'EOF'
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
EOF

cat > backend/app/reporters/html_single.py << 'EOF'
from pathlib import Path
import orjson

def render_html_single(report: dict, output: Path) -> Path:
    """Минимальная реализация single-file HTML — полный HTML в frontend."""
    html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8"/>
  <title>CRYPTOGRAND — {report['meta']['address']}</title>
  <style>
    body {{ font-family: system-ui; margin: 2rem; }}
    pre {{ background: #f5f5f5; padding: 1rem; overflow: auto; }}
  </style>
</head>
<body>
  <h1>CRYPTOGRAND</h1>
  <p>Адрес: <code>{report['meta']['address']}</code></p>
  <p>Сеть: {report['meta']['chain']} · Глубина: {report['meta']['depth']}</p>
  <pre id="data"></pre>
  <script id="report-data" type="application/json">{orjson.dumps(report).decode()}</script>
  <script>
    const DATA = JSON.parse(document.getElementById('report-data').textContent);
    document.getElementById('data').textContent = JSON.stringify(DATA.summary, null, 2);
  </script>
</body>
</html>"""
    output.write_text(html, encoding="utf-8")
    return output
EOF

echo "✓ reporters created"

# ─────────────────────────────────────────────────────────────────
# JOBS + PIPELINE + MAIN
# ─────────────────────────────────────────────────────────────────

cat > backend/app/jobs.py << 'EOF'
import asyncio
import logging
import shutil
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class JobManager:
    def __init__(self, db_path: Path, jobs_dir: Path, ttl_days: int = 30):
        self.db_path = db_path
        self.jobs_dir = jobs_dir
        self.ttl_days = ttl_days
        self._cache: dict[str, dict[str, Any]] = {}
        self._ws_subs: dict[str, list] = {}
        self._create_counter = 0
        self._init_db()
        self._cleanup_old()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=30000")
        return conn

    def _init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._conn()) as conn, conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    job_id TEXT PRIMARY KEY,
                    address TEXT NOT NULL,
                    chain TEXT NOT NULL,
                    depth TEXT NOT NULL,
                    status TEXT NOT NULL,
                    stage TEXT,
                    progress REAL DEFAULT 0.0,
                    error TEXT,
                    report_dir TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

    def _cleanup_old(self) -> None:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=self.ttl_days)).isoformat()
        crash_cutoff = (datetime.now(timezone.utc) - timedelta(minutes=30)).isoformat()
        with closing(self._conn()) as conn, conn:
            conn.execute(
                "UPDATE jobs SET status='failed', error='Server crashed during analysis' "
                "WHERE status IN ('processing', 'queued') AND updated_at < ?",
                (crash_cutoff,),
            )
            old = conn.execute(
                "SELECT job_id FROM jobs WHERE created_at < ?", (cutoff,)
            ).fetchall()
            conn.execute("DELETE FROM jobs WHERE created_at < ?", (cutoff,))
        for (job_id,) in old:
            self._cache.pop(job_id, None)
            shutil.rmtree(self.jobs_dir / job_id, ignore_errors=True)

    def create(self, job_id: str, address: str, chain: str, depth: str) -> dict[str, Any]:
        self._create_counter += 1
        if self._create_counter % 20 == 0:
            self._cleanup_old()
        now = datetime.now(timezone.utc).isoformat()
        report_dir = self.jobs_dir / job_id
        try:
            report_dir.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise RuntimeError(f"Cannot create job dir {report_dir}: {e}") from e
        status = {
            "job_id": job_id, "status": "queued", "stage": "queued",
            "progress": 0.0, "error": None, "report_dir": str(report_dir),
        }
        with closing(self._conn()) as conn, conn:
            conn.execute(
                "INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (job_id, address, chain, depth, "queued", "queued",
                 0.0, None, str(report_dir), now, now),
            )
        self._cache[job_id] = status
        return status

    def get(self, job_id: str) -> dict[str, Any] | None:
        if job_id in self._cache:
            return self._cache[job_id]
        with closing(self._conn()) as conn:
            row = conn.execute(
                "SELECT job_id, status, stage, progress, error, report_dir "
                "FROM jobs WHERE job_id = ?", (job_id,),
            ).fetchone()
        if not row:
            return None
        status = dict(zip(
            ("job_id", "status", "stage", "progress", "error", "report_dir"), row
        ))
        self._cache[job_id] = status
        return status

    async def update_progress(self, job_id: str, stage: str, progress: float) -> None:
        now = datetime.now(timezone.utc).isoformat()
        if job_id in self._cache:
            self._cache[job_id].update({"stage": stage, "progress": progress})
        with closing(self._conn()) as conn, conn:
            conn.execute(
                "UPDATE jobs SET stage=?, progress=?, updated_at=? WHERE job_id=?",
                (stage, progress, now, job_id),
            )
        await self._broadcast(job_id, {
            "job_id": job_id, "stage": stage, "progress": progress, "status": "processing",
        })

    async def finalize(self, job_id: str, error: str | None = None) -> None:
        now = datetime.now(timezone.utc).isoformat()
        update = ({"status": "done", "stage": "done", "progress": 1.0, "error": None}
                  if error is None else {"status": "failed", "error": error})
        if job_id in self._cache:
            self._cache[job_id].update(update)
        with closing(self._conn()) as conn, conn:
            conn.execute(
                "UPDATE jobs SET status=?, error=?, updated_at=? WHERE job_id=?",
                (update["status"], error, now, job_id),
            )
        await self._broadcast(job_id, {**update, "job_id": job_id})
        for ws in self._ws_subs.pop(job_id, []):
            try:
                await ws.close()
            except Exception:
                pass

    def find_active(self, address: str, chain: str) -> dict | None:
        cutoff = (datetime.now(timezone.utc) - timedelta(minutes=30)).isoformat()
        with closing(self._conn()) as conn:
            row = conn.execute(
                "SELECT job_id FROM jobs WHERE address=? AND chain=? "
                "AND status IN ('queued','processing') AND updated_at >= ? "
                "ORDER BY created_at DESC LIMIT 1",
                (address, chain, cutoff),
            ).fetchone()
        return self.get(row[0]) if row else None

    def active_count(self) -> int:
        with closing(self._conn()) as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM jobs WHERE status IN ('queued','processing')"
            ).fetchone()
        return row[0] if row else 0

    def subscribe(self, job_id: str, ws) -> None:
        self._ws_subs.setdefault(job_id, []).append(ws)

    def unsubscribe(self, job_id: str, ws) -> None:
        if job_id in self._ws_subs:
            try:
                self._ws_subs[job_id].remove(ws)
            except ValueError:
                pass

    async def _broadcast(self, job_id: str, payload: dict) -> None:
        for ws in list(self._ws_subs.get(job_id, [])):
            try:
                await asyncio.wait_for(ws.send_json(payload), timeout=2.0)
            except (Exception, asyncio.TimeoutError):
                self.unsubscribe(job_id, ws)

    def report_dir(self, job_id: str) -> Path:
        return self.jobs_dir / job_id
EOF

cat > backend/app/pipeline.py << 'EOF'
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
EOF

cat > backend/app/main.py << 'EOF'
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
EOF

echo "✓ jobs + pipeline + main created"

# ─────────────────────────────────────────────────────────────────
# CONFIG (YAML + CSV)
# ─────────────────────────────────────────────────────────────────

cat > config/anomalies.yaml << 'EOF'
new_counterparty:
  enabled: true
  warmup: 10
  max_counterparties_threshold: 1000
  severity: medium

amount_outlier:
  enabled: true
  k: 3.0
  min_samples: 5
  severity: medium

deep_trace_tree:
  enabled: true
  max_depth: 5
  severity: low

high_revert_rate:
  enabled: true
  min_count: 10
  max_fail_rate: 0.3
  severity: medium

sanctioned_counterparty:
  enabled: true
  severity: high
EOF

cat > config/counterparties.csv << 'EOF'
address,label,category
0x28c6c06298d514db089934071355e5743bf21d60,Binance 14,exchange
0x21a31ee1afc51d94c2efccaa2092ad1028285549,Binance 15,exchange
0xdfd5293d8e347dfe59e90efd55b2956a1343963d,Binance 16,exchange
0x564286362092d8e7936f0549571a803b203aaced,Binance 18,exchange
0x0681d8db095565fe8a346fa0277bffde9c0edbbf,Binance 19,exchange
0x3f5ce5fbfe3e9af3971dd833d26ba9b5c936f0be,Binance 1,exchange
0xd551234ae421e3bcba99a0da6d736074f22192ff,Binance 2,exchange
0xf977814e90da44bfa03b6295a0616a897441acec,Binance 8,exchange
0x742d35cc6634c0532925a3b844bc9e7595f0beb,USDC Treasury,stablecoin
0x40b38765696e3d5d8d9d834d8aad4bb6e418e489,Coinbase 2,exchange
0x71660c4005ba85c37ccec55d0c4493e66fe775d3,Coinbase 3,exchange
0x503828976d22510aad0201ac7ec88293211d23da,Coinbase 4,exchange
0xddfabcdc4d8ffc6d5beaf154f18b778f892a0740,Coinbase 5,exchange
0x3cd751e6b0078be393132286c442345e5dc49699,Coinbase 6,exchange
0xb5d85cbf7cb3ee0d56b3bb207d5fc4b82f43f511,Coinbase 7,exchange
0xeb2629a2734e272bcc07bda959863f316f4bd4cf,Coinbase 8,exchange
0xa9d1e08c7793af67e9d92fe308d5697fb81d3e43,Coinbase 10,exchange
0xd24400ae8bfebb18ca3696366cbea07584584b67,Kraken,exchange
0x2910543af39aba0cd09dbb2d50200b3e800a63d2,Kraken 2,exchange
0x0a869d79a7052c7f1b55a8bab4688e473b441139,Kraken 3,exchange
0xae2d4617c862309a3d75a0ffb358c7a5009c673f,Kraken 4,exchange
0x43984d578803891dfa9706bdeee6078d80cfc79e,Kraken 5,exchange
0x66c57bf505a85a74609d2c83e94aabb26d691e1f,Kraken 6,exchange
0xda9dfa130df4de4673b89022ee50ff26f6ea73cf,Kraken 13,exchange
0x9bf4001d307dfd62b26a2f1307ee0c0307632d59,Kraken 14,exchange
0xf16e9b0d03470827a95cdfd0cb8a8a3b46969b91,Bitfinex 1,exchange
0x7a250d5630b4cf539739df2c5dacb4c659f2488d,Uniswap V2 Router,defi
0xe592427a0aece92de3edee1f18e0157c05861564,Uniswap V3 Router,defi
0x68b3465833fb72a70ecdf485e0e4c7bd8665fc45,Uniswap V3 Router 2,defi
0x1111111254eeb25477b68fb85ed929f73a960582,1inch Router,defi
0x881d40237659c251811cec9c364ef91dc08d300c,Metamask Swap,defi
0x00000000219ab540356cbb839cbe05303d7705fa,ETH2 Deposit Contract,protocol
EOF

cat > config/sanctioned_addresses.csv << 'EOF'
address,note
0x8576acc5c05d6ce88f4e49bf65bdf0c2f58f913b,OFAC SDN - Garantex
0x098b716b8aaf21512996dc57eb0615e2383e2f96,OFAC SDN - Lazarus Group
0x7f367cc41522ce07553e823bf3be79a889debe1b,OFAC SDN
0x1da5821544e25c636c1417ba96ace78f9e8fd7f9,OFAC SDN
0x72a5843cc08275c8171e582972aa4fda8c397b2a,OFAC SDN
0xd882cfc20f52f2599d84b8e8d58f7fb07c7c4772,OFAC SDN
0x9f4cda013e354b8fc285bf4b9a60460cee7f7ea9,OFAC SDN
0x19aa5fe80d33a56d56c78e82ea5e50e5d80b4dff,OFAC SDN - Hydra
EOF

cat > config/selectors.csv << 'EOF'
hex_signature,text_signature
0xa9059cbb,transfer(address,uint256)
0x23b872dd,transferFrom(address,address,uint256)
0x095ea7b3,approve(address,uint256)
0x70a08231,balanceOf(address)
0x18160ddd,totalSupply()
0xdd62ed3e,allowance(address,address)
0x2e1a7d4d,withdraw(uint256)
0xd0e30db0,deposit()
0x38ed1739,swapExactTokensForTokens(uint256,uint256,address[],address,uint256)
0x7ff36ab5,swapExactETHForTokens(uint256,address[],address,uint256)
EOF

echo "✓ config created"

# ─────────────────────────────────────────────────────────────────
# DONE
# ─────────────────────────────────────────────────────────────────

echo ""
echo "=========================================="
echo "✓ BACKEND BOOTSTRAP COMPLETE"
echo "=========================================="
echo ""
echo "Проверьте импорты:"
echo "  cd ~/myprojects/cryptogrand"
echo "  python -c 'from app.models import *; print(\"✓ models OK\")'"
echo "  python -c 'from app.main import app; print(\"✓ main OK\")'"
echo ""
echo "Запустите backend:"
echo "  cd ~/myprojects/cryptogrand/backend"
echo "  uvicorn app.main:app --reload --port 8000"
echo ""
echo "Проверьте через curl:"
echo "  curl http://localhost:8000/api/config"
echo "  open http://localhost:8000/docs"
