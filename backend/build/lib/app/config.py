from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    data_dir: Path


    @staticmethod
    def load() -> "Settings":
        raw = os.getenv("TWIN_DATA_DIR", "data")
        return Settings(data_dir=Path(raw).resolve())
