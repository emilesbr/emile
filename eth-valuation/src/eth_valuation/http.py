"""Session HTTP commune : délais, reprises avec attente exponentielle."""
from __future__ import annotations

import time

import requests

UA = "eth-valuation/2.0 (recherche personnelle)"


class HttpError(RuntimeError):
    def __init__(self, status: int, url: str, body: str):
        super().__init__(f"HTTP {status} sur {url.split('?')[0]} : {body[:200]}")
        self.status = status


def get_json(url: str, params: dict | None = None, headers: dict | None = None,
             timeout: int = 120, retries: int = 4):
    h = {"User-Agent": UA, **(headers or {})}
    for attempt in range(retries + 1):
        try:
            r = requests.get(url, params=params, headers=h, timeout=timeout)
        except (requests.ConnectionError, requests.Timeout):
            if attempt == retries:
                raise
            time.sleep(2 ** attempt)
            continue
        if r.status_code in (408, 429, 500, 502, 503, 504) and attempt < retries:
            time.sleep(2 ** attempt * (5 if r.status_code == 429 else 1))
            continue
        if r.status_code != 200:
            raise HttpError(r.status_code, r.url, r.text)
        return r.json()
    raise RuntimeError("inatteignable")
