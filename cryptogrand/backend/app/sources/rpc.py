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
