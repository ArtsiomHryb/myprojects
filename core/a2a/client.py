import hmac
import hashlib
import json
import os
import secrets
import time
import logging
from typing import Optional

from dotenv import load_dotenv
import httpx

load_dotenv()

logger = logging.getLogger(__name__)

DEFAULT_URL = os.getenv("A2A_URL", "http://127.0.0.1:8765")


class A2AClient:
    def __init__(self, secret_hex: str, base_url: str = DEFAULT_URL):
        self.secret = bytes.fromhex(secret_hex)
        self.base_url = base_url.rstrip("/")

    def _sign(self, nonce: str, ts: int, payload: bytes) -> str:
        h = hmac.new(self.secret, digestmod=hashlib.sha256)
        h.update(nonce.encode())
        h.update(str(ts).encode())
        h.update(payload)
        return h.hexdigest()

    def call(self, action: str, data: str = "", timeout: float = 30.0) -> dict:
        nonce = secrets.token_hex(16)
        ts = int(time.time())

        payload_str = json.dumps(
            {"action": action, "data": data},
            separators=(",", ":"),
            ensure_ascii=True,
        )
        payload_bytes = payload_str.encode("utf-8")
        sig = self._sign(nonce, ts, payload_bytes)

        body_str = (
            '{"nonce":"' + nonce + '",'
            '"timestamp":' + str(ts) + ','
            '"payload":' + payload_str + '}'
        )
        body_bytes = body_str.encode("utf-8")

        try:
            r = httpx.post(
                f"{self.base_url}/task",
                content=body_bytes,
                headers={
                    "X-Signature": sig,
                    "Content-Type": "application/json",
                },
                timeout=timeout,
            )
            r.raise_for_status()
            return r.json()
        except httpx.HTTPError as e:
            logger.error(f"A2A ошибка: {e}")
            return {"ok": False, "error": str(e)}

    def ping(self) -> dict:
        return self.call("ping")


def get_client() -> Optional[A2AClient]:
    secret = os.getenv("A2A_SECRET")
    if not secret:
        logger.warning("A2A_SECRET не задан — Go-исполнитель недоступен")
        return None
    return A2AClient(secret)


a2a_client = get_client()
