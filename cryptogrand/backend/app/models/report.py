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
