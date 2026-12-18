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
