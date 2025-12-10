from typing import Any

from app.utils import thread_print


def run_cli(peer: Any) -> None:
    thread_print("P2PChat CLI. Type /peers to list peers, /quit to exit.")
    try:
        while True:
            try:
                line = input("> ")
            except EOFError:
                break
            if line is None:
                continue
            text = line.strip()
            if not text:
                continue
            if text in {"/quit", "/exit"}:
                break
            if text == "/peers":
                peers = peer.list_peers()
                if not peers:
                    thread_print("No known peers.")
                else:
                    thread_print("Known peers:")
                    for info in peers:
                        name = info.get("username") or "?"
                        thread_print(f"  - {name} {info['host']}:{info['port']}")
                continue
            peer.send_chat(text)
    except KeyboardInterrupt:
        pass
    finally:
        peer.stop()
