import argparse
import json
import signal
import sys
from pathlib import Path

from app.peer import Peer
from ui.cli import run_cli


BASE_DIR = Path(__file__).resolve().parent
CONFIG_DIR = BASE_DIR / "config"
SETTINGS_PATH = CONFIG_DIR / "settings.json"


def load_settings() -> dict:
    if SETTINGS_PATH.exists():
        try:
            with SETTINGS_PATH.open("r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def parse_args() -> argparse.Namespace:
    settings = load_settings()
    parser = argparse.ArgumentParser(description="P2P decentralized chat node")
    parser.add_argument("--username", default=settings.get("username", "peer"))
    parser.add_argument("--host", default=settings.get("host", "127.0.0.1"))
    parser.add_argument(
        "--port",
        type=int,
        default=int(settings.get("port", 5000)),
        help="TCP port to listen on",
    )
    parser.add_argument(
        "--buffer-size",
        type=int,
        default=int(settings.get("buffer_size", 4096)),
        help="Socket receive buffer size in bytes",
    )
    parser.add_argument(
        "--ui",
        choices=["cli", "gui"],
        default="cli",
        help="User interface type",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    peer = Peer(
        username=args.username,
        host=args.host,
        port=args.port,
        config_dir=CONFIG_DIR,
        buffer_size=args.buffer_size,
    )

    def shutdown(signum=None, frame=None) -> None:  # type: ignore[override]
        peer.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    try:
        signal.signal(signal.SIGTERM, shutdown)
    except (AttributeError, ValueError):
        # SIGTERM may not be available or settable on some platforms
        pass

    peer.start()

    if args.ui == "cli":
        run_cli(peer)
    else:
        from ui.gui import run_gui

        run_gui(peer)

    peer.stop()


if __name__ == "__main__":
    main()
