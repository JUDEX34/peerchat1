from typing import Any

from app.utils import thread_print
from .cli import run_cli


def run_gui(peer: Any) -> None:
    thread_print("GUI mode is not implemented yet. Falling back to CLI.")
    run_cli(peer)
