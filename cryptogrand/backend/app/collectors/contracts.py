import asyncio
from app.models.contract import ContractInfo
from app.models.transaction import Transaction
from app.sources.base import DataSource

_EXPLORERS = {
    "ethereum": "etherscan.io",
    "polygon": "polygonscan.com",
    "arbitrum": "arbiscan.io",
    "optimism": "optimistic.etherscan.io",
    "base": "basescan.org",
}


async def collect_contracts(
    txs: list[Transaction], source: DataSource, chain: str,
) -> dict[str, ContractInfo]:
    addrs = {tx.to_addr for tx in txs if tx.to_addr}
    if not addrs:
        return {}
    sem = asyncio.Semaphore(10)
    explorer = _EXPLORERS.get(chain, "etherscan.io")

    async def fetch(addr: str):
        async with sem:
            abi = await source.get_contract_abi(addr)
            src = await source.get_contract_source(addr) if abi else None
            return addr, ContractInfo(
                address=addr, abi=abi, verified=bool(abi),
                source_url=f"https://{explorer}/address/{addr}#code" if abi else None,
                source_code_available=src is not None,
            )

    results = await asyncio.gather(*(fetch(a) for a in addrs), return_exceptions=True)
    out: dict[str, ContractInfo] = {}
    for r in results:
        if isinstance(r, Exception):
            continue
        addr, info = r
        out[addr] = info
    return out
