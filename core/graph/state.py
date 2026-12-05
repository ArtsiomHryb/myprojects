import operator
from typing import TypedDict, Annotated, List, Dict, Optional


class EvidenceItem(TypedDict):
    source: str
    content: str
    confidence: float


class ConsciousState(TypedDict):
    user_intent: str
    current_task: str
    constraints: List[str]


class GraphState(TypedDict):
    messages: Annotated[List[Dict[str, str]], operator.add]
    intent: str
    conscious_state: ConsciousState
    bounded_evidence: Annotated[List[EvidenceItem], operator.add]
    state_hash: str
    resolution: Optional[str]
    mean_token_prob: float
    memory_processed: bool
