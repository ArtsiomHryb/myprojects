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
