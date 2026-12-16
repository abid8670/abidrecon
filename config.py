"""Runtime settings. Change with environment variables if needed."""

import os
from dataclasses import dataclass


def _int(name, default):
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


@dataclass
class Settings:
    host: str = os.environ.get("RECON_HOST", "127.0.0.1")
    port: int = _int("RECON_PORT", 5000)
    request_timeout: int = _int("RECON_REQUEST_TIMEOUT", 12)
    command_timeout: int = _int("RECON_COMMAND_TIMEOUT", 20)
    max_subdomains: int = _int("RECON_MAX_SUBDOMAINS", 200)
    scan_threads: int = _int("RECON_SCAN_THREADS", 24)
    debug: bool = os.environ.get("RECON_DEBUG", "0") == "1"


SETTINGS = Settings()
