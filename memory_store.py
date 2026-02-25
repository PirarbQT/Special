from __future__ import annotations
import json
import os
from typing import Any, Dict, Optional


class MemoryStore:
    def __init__(self, base_dir: str = "memory") -> None:
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    def _path(self, run_id: str) -> str:
        return os.path.join(self.base_dir, f"{run_id}.json")

    def save(self, run_id: str, data: Dict[str, Any]) -> None:
        path = self._path(run_id)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load(self, run_id: str) -> Optional[Dict[str, Any]]:
        path = self._path(run_id)
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)