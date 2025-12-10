import json
import socket
import threading
from typing import Any, Callable, Dict, Tuple


OnMessageCallback = Callable[[Dict[str, Any], Tuple[str, int]], None]


class NetworkNode:
    def __init__(self, host: str, port: int, buffer_size: int, on_message: OnMessageCallback) -> None:
        self.host = host
        self.port = int(port)
        self.buffer_size = buffer_size
        self.on_message = on_message
        self._server_socket: socket.socket | None = None
        self._running = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._running.is_set():
            return
        self._running.set()
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((self.host, self.port))
        server.listen()
        self._server_socket = server
        thread = threading.Thread(target=self._accept_loop, daemon=True)
        self._thread = thread
        thread.start()

    def stop(self) -> None:
        self._running.clear()
        if self._server_socket is not None:
            try:
                self._server_socket.close()
            except OSError:
                pass
            self._server_socket = None

    def _accept_loop(self) -> None:
        while self._running.is_set():
            try:
                client, addr = self._server_socket.accept()  # type: ignore[union-attr]
            except OSError:
                break
            thread = threading.Thread(target=self._handle_client, args=(client, addr), daemon=True)
            thread.start()

    def _handle_client(self, client: socket.socket, addr: Tuple[str, int]) -> None:
        with client:
            data = b""
            while True:
                try:
                    chunk = client.recv(self.buffer_size)
                except OSError:
                    return
                if not chunk:
                    break
                data += chunk
                if len(chunk) < self.buffer_size:
                    break
            if not data:
                return
            try:
                text = data.decode("utf-8").strip()
                if not text:
                    return
                message = json.loads(text)
            except Exception:
                return
            try:
                self.on_message(message, (addr[0], int(addr[1])))
            except Exception:
                return

    def send_message(self, host: str, port: int, message: Dict[str, Any]) -> None:
        payload = (json.dumps(message) + "\n").encode("utf-8")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.settimeout(3.0)
            sock.connect((host, int(port)))
            sock.sendall(payload)
        except OSError:
            return
        finally:
            try:
                sock.close()
            except OSError:
                return
