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
