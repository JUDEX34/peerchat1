from typing import Any, Dict, List, Tuple, TYPE_CHECKING

from .utils import thread_print

if TYPE_CHECKING:
    from .peer import Peer


CHAT = "CHAT"
JOIN = "JOIN"
LEAVE = "LEAVE"
PEER_LIST = "PEER_LIST"


class MessageHandler:
    def __init__(self, peer: "Peer") -> None:
        self.peer = peer

    def handle(self, message: Dict[str, Any], addr: Tuple[str, int]) -> None:
        mtype = message.get("type")
        if mtype == CHAT:
            self._handle_chat(message)
        elif mtype == JOIN:
            self._handle_join(message)
        elif mtype == LEAVE:
            self._handle_leave(message)
        elif mtype == PEER_LIST:
            self._handle_peer_list(message)

    def _handle_chat(self, message: Dict[str, Any]) -> None:
        sender = message.get("sender", {})
        payload = message.get("payload", {})
        text = str(payload.get("text", ""))
        timestamp = str(payload.get("timestamp", ""))
        username = str(sender.get("username", "?"))
        line = f"[{timestamp}] {username}: {text}"
        thread_print(line)
        self.peer.append_history_line(line)

    def _handle_join(self, message: Dict[str, Any]) -> None:
        payload = message.get("payload", {})
        info = payload.get("peer") or message.get("sender") or {}
        host = info.get("host")
        port = info.get("port")
        if host is None or port is None:
            return
        username = info.get("username")
        added = self.peer.add_peer(str(host), int(port), username=username)
        if added:
            if username:
                thread_print(f"[JOIN] {username} {host}:{port}")
            else:
                thread_print(f"[JOIN] {host}:{port}")
        try:
            self.peer.send_peer_list_to(str(host), int(port))
        except Exception:
            return

    def _handle_leave(self, message: Dict[str, Any]) -> None:
        payload = message.get("payload", {})
        info = payload.get("peer") or message.get("sender") or {}
        host = info.get("host")
        port = info.get("port")
        if host is None or port is None:
            return
        username = info.get("username")
        removed = self.peer.remove_peer(str(host), int(port))
        if removed:
            if username:
                thread_print(f"[LEAVE] {username} {host}:{port}")
            else:
                thread_print(f"[LEAVE] {host}:{port}")

    def _handle_peer_list(self, message: Dict[str, Any]) -> None:
        payload = message.get("payload", {})
        peers: List[Dict[str, Any]] = payload.get("peers") or []
        changed = False
        for info in peers:
            host = info.get("host")
            port = info.get("port")
            if host is None or port is None:
                continue
            username = info.get("username")
            if self.peer.add_peer(str(host), int(port), username=username):
                changed = True
        if changed:
            thread_print("[PEERS] Known peers:")
            for p in self.peer.list_peers():
                name = p.get("username") or "?"
                thread_print(f"  - {name} {p['host']}:{p['port']}")
