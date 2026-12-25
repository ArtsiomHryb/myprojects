from functools import lru_cache
from app.config import get_settings
from app.sources.etherscan import EtherscanSource

_CHAINS = {
    "ethereum": "https://api.etherscan.io/api",
    "polygon":  "https://api.polygonscan.com/api",
    "arbitrum": "https://api.arbiscan.io/api",
    "optimism": "https://api-optimistic.etherscan.io/api",
    "base":     "https://api.basescan.org/api",
}


@lru_cache(maxsize=8)
def get_source(chain: str) -> EtherscanSource:
    if chain not in _CHAINS:
        raise ValueError(f"Unsupported chain: {chain}")
    s = get_settings()
    return EtherscanSource(
        chain=chain,
        base_url=_CHAINS[chain],
        api_key=s.etherscan_api_key,
        rate_limit=s.etherscan_rate_limit,
    )


def reset_source() -> None:
    get_source.cache_clear()
