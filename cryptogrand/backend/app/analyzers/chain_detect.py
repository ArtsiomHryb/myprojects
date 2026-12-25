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
