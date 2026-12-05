import hashlib
import json


def compute_state_hash(state: dict) -> str:
    payload = f"{state.get('intent', '')}|{json.dumps(state.get('conscious_state', {}), sort_keys=True)}"
    return hashlib.sha256(payload.encode()).hexdigest()
