from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from .message_handler import CHAT, JOIN, LEAVE, PEER_LIST, MessageHandler
from .network import NetworkNode
from .utils import generate_message_id, load_json, now_timestamp, save_json, thread_print


class Peer:
    def __init__(
        self,
        username: str,
        host: str,
        port: int,
        config_dir: Path,
        buffer_size: int = 4096,
    ) -> None:
        self.username = username
        self.host = host
        self.port = int(port)
        self.buffer_size = buffer_size
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.peers_path = self.config_dir / "peers.json"
        self.history_path = self.config_dir / f"history_{self.username}.log"
        self.peers: Dict[Tuple[str, int], Dict[str, Any]] = {}
        self._seen_messages: Set[str] = set()
        self._running = False
        self.network = NetworkNode(self.host, self.port, self.buffer_size, self._on_raw_message)
        self.message_handler = MessageHandler(self)
        self._load_peers_from_config()

    def start(self) -> None:
        if self._running:
            return
        self.network.start()
        self._running = True
        thread_print(f"[START] {self.username} listening on {self.host}:{self.port}")
        self._announce_join()

    def stop(self) -> None:
        if not self._running:
            return
        try:
            self._send_leave()
        except Exception:
            pass
        self._running = False
        self.network.stop()
        save_json(self.peers_path, self._peers_as_list())
        thread_print("[STOP] Peer stopped")

    def _on_raw_message(self, message: Dict[str, Any], addr: Tuple[str, int]) -> None:
        mid = message.get("id")
        if isinstance(mid, str):
            if mid in self._seen_messages:
                return
            self._seen_messages.add(mid)
        mtype = message.get("type")
        if mtype in {CHAT, JOIN, LEAVE}:
            self.broadcast(message)
        self.message_handler.handle(message, addr)

    def _load_peers_from_config(self) -> None:
        data = load_json(self.peers_path, [])
        for info in data:
            host = info.get("host")
            port = info.get("port")
            if host is None or port is None:
                continue
            username = info.get("username")
            self.add_peer(str(host), int(port), username=username, save=False)

    def _peers_as_list(self) -> List[Dict[str, Any]]:
        return [
            {"host": h, "port": p, "username": info.get("username")}
            for (h, p), info in self.peers.items()
        ]

    def add_peer(
        self,
        host: str,
        port: int,
        username: Optional[str] = None,
        save: bool = True,
    ) -> bool:
        host = str(host)
        port = int(port)
        if host == self.host and port == self.port:
            return False
        key = (host, port)
        existing = self.peers.get(key)
        if existing is not None:
            if username and not existing.get("username"):
                existing["username"] = username
                if save:
                    save_json(self.peers_path, self._peers_as_list())
                return True
            return False
        self.peers[key] = {"host": host, "port": port, "username": username}
        if save:
            save_json(self.peers_path, self._peers_as_list())
        return True

    def remove_peer(self, host: str, port: int, save: bool = True) -> bool:
        key = (str(host), int(port))
        if key in self.peers:
            del self.peers[key]
            if save:
                save_json(self.peers_path, self._peers_as_list())
            return True
        return False

    def list_peers(self) -> List[Dict[str, Any]]:
        return self._peers_as_list()

    def _build_message(self, mtype: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": generate_message_id(),
            "type": mtype,
            "sender": {
                "username": self.username,
                "host": self.host,
                "port": self.port,
            },
            "payload": payload,
        }

    def broadcast(self, message: Dict[str, Any]) -> None:
        for info in self.peers.values():
            host = str(info.get("host"))
            port = int(info.get("port"))
            if host == self.host and port == self.port:
                continue
            try:
                self.network.send_message(host, port, message)
            except Exception:
                continue

    def send_chat(self, text: str) -> None:
        payload = {"text": text, "timestamp": now_timestamp()}
        message = self._build_message(CHAT, payload)
        self._seen_messages.add(message["id"])
        line = f"[{payload['timestamp']}] {self.username}: {text}"
        thread_print(line)
        self.append_history_line(line)
        self.broadcast(message)

    def append_history_line(self, line: str) -> None:
        self.history_path.parent.mkdir(parents=True, exist_ok=True)
        with self.history_path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")

    def _announce_join(self) -> None:
        if not self.peers:
            return
        payload = {"peer": {"username": self.username, "host": self.host, "port": self.port}}
        message = self._build_message(JOIN, payload)
        self._seen_messages.add(message["id"])
        for info in self.peers.values():
            host = str(info.get("host"))
            port = int(info.get("port"))
            if host == self.host and port == self.port:
                continue
            self.network.send_message(host, port, message)

    def _send_leave(self) -> None:
        if not self.peers:
            return
        payload = {"peer": {"username": self.username, "host": self.host, "port": self.port}}
        message = self._build_message(LEAVE, payload)
        self._seen_messages.add(message["id"])
        self.broadcast(message)

    def send_peer_list_to(self, host: str, port: int) -> None:
        peers = self._peers_as_list()
        peers.append({"host": self.host, "port": self.port, "username": self.username})
        payload = {"peers": peers}
        message = self._build_message(PEER_LIST, payload)
        self._seen_messages.add(message["id"])
        self.network.send_message(str(host), int(port), message)
