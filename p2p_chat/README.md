# peerchat

`peerchat` is a decentralized peer-to-peer chat system where every node is both a client and a server. Peers communicate directly over TCP sockets, broadcast messages to each other, and cooperate to keep the network updated — there is **no central server**.

This project is designed as a small distributed-systems demo: it shows decentralization, direct peer communication, cooperation via message relaying, and basic fault tolerance (the chat keeps working when some peers go offline).

## Features

- Decentralized architecture (no central coordinator)
- Each peer listens on its own TCP port
- Message broadcast to all known peers (with loop prevention using message IDs)
- `JOIN` / `LEAVE` announcements and basic peer discovery
- Peer list synchronization via `PEER_LIST` messages
- Local chat history log per user
- CLI interface (default)
- Optional stub for GUI (Tkinter) and file transfer

## Project Structure

From the repository root (`peerchat/`) you’ll find the Python code under `p2p_chat/`:

- `p2p_chat/run.py` – entrypoint for starting a peer and launching the UI
- `p2p_chat/app/`
  - `peer.py` – `Peer` node: identity, peer list, broadcasting, join/leave
  - `network.py` – TCP sockets and listener thread
  - `message_handler.py` – parses and processes incoming messages
  - `file_transfer.py` – placeholder for optional file transfer
  - `utils.py` – timestamps, thread-safe printing, JSON helpers
- `p2p_chat/ui/`
  - `cli.py` – command-line chat UI
  - `gui.py` – minimal Tkinter stub (currently falls back to CLI)
- `p2p_chat/config/`
  - `peers.json` – known peers used for bootstrapping and discovery
  - `settings.json` – default username, host, port, buffer size

## Message Types

Peers exchange JSON messages over TCP. The core message types are:

- `CHAT` – chat messages
- `JOIN` – peer announcing it has joined
- `LEAVE` – peer announcing it is leaving
- `PEER_LIST` – list of known peers for synchronization

Each message carries a unique `id` so peers avoid processing or rebroadcasting the same message multiple times.

## Getting Started

### 1. Requirements

- Python 3.8+ (tested with CPython 3.x)

### 2. Run the first peer

From the repository root (the folder named `peerchat` that contains the `p2p_chat/` directory):

```bash
python p2p_chat/run.py --username alice --port 5000
```

This starts a `peerchat` node listening on `127.0.0.1:5000`.

### 3. Configure bootstrap peers

Bootstrap peers are stored in `p2p_chat/config/peers.json`. A simple example looks like:

```json
[
  {
    "host": "127.0.0.1",
    "port": 5000,
    "username": "alice"
  }
]
```

Any **new** peer reads this file at startup and uses the entries as known peers to contact and announce `JOIN`. You can add multiple entries here (e.g. different ports or machines on your LAN).

### 4. Run a second peer

Open another terminal in the same `peerchat` project root and run, for example:

```bash
python p2p_chat/run.py --username bob --port 5001
```

Because `peers.json` contains at least one reachable bootstrap peer (such as `127.0.0.1:5000`), the second node will:

1. Connect to the bootstrap peer.
2. Send a `JOIN` message.
3. Receive a `PEER_LIST` response and update its local peer list.

Now both peers know about each other and can exchange `CHAT` messages.

### 5. Chat commands (CLI)

In the CLI UI you can:

- Type a line and press Enter – send a chat message to the network
- `/peers` – list currently known peers
- `/quit` or `/exit` – leave the chat and shut down the peer

Incoming messages and join/leave events are printed asynchronously from the background listener thread.

### 6. Configuration

- `p2p_chat/config/settings.json` – default values for:
  - `username`
  - `host`
  - `port`
  - `buffer_size`
- `p2p_chat/config/peers.json` – list of bootstrap peers used for discovery.

You can edit these files to change defaults or to add known remote peers (e.g. other machines on your LAN).

## Notes and Limitations

- This is a teaching/learning implementation, not hardened for production.
- Messages are unencrypted and unauthenticated.
- The network uses a simple flooding mechanism with ID-based deduplication for broadcasting.
- NAT traversal, advanced failure detection, and reliability mechanisms are not implemented.

Future extensions can add end-to-end encryption, improved peer discovery, richer file transfer, and a full GUI.
