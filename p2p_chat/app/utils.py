import json
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

_print_lock = threading.Lock()


def thread_print(*args: Any, **kwargs: Any) -> None:
    with _print_lock:
        print(*args, **kwargs)


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def generate_message_id() -> str:
    return uuid.uuid4().hex


def now_timestamp() -> str:
    return datetime.utcnow().isoformat(timespec="seconds")
