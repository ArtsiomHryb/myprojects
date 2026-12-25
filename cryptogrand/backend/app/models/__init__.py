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
