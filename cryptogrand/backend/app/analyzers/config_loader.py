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
