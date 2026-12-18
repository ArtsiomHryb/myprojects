from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    etherscan_api_key: str = ""
    eth_rpc_url: str = ""
    dune_api_key: str = ""

    etherscan_rate_limit: int = 5
    max_flow_nodes: int = 200
    jobs_ttl_days: int = 30
    max_concurrent_jobs: int = 3
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
