from pathlib import Path
from typing import Any, Dict


def encode_file(path: Path) -> Dict[str, Any]:
    raise NotImplementedError


def decode_file(payload: Dict[str, Any], target_dir: Path) -> Path:
    raise NotImplementedError
