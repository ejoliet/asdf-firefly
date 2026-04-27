from __future__ import annotations

import atexit
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FireflyConfig:
    url: str = "https://firefly.ipac.caltech.edu"
    keep_temp: bool = False


def load_firefly_config() -> FireflyConfig:
    return FireflyConfig(
        url=os.environ.get("ASDF_FIREFLY_URL", FireflyConfig.url),
        keep_temp=_env_flag("ASDF_FIREFLY_KEEP_TEMP"),
    )


def _env_flag(name: str) -> bool:
    value = os.environ.get(name)
    return value is not None and value.lower() not in {"", "0", "false", "no", "off"}


def keep_or_cleanup(path: Path, *, keep: bool) -> Path:
    if keep:
        return path
    atexit.register(path.unlink, missing_ok=True)
    return path
