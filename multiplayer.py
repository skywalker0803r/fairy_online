import json
import queue
import socket
import threading


MAX_MESSAGE_BYTES = 4096
MAX_PLAYERS = 16


class MultiplayerClient:
    def __init__(self):
        self._socket = None
        self._reader_thread = None
        self._send_lock = threading.Lock()
        self._events = queue.Queue()
        self._connected = False
        self.player_id = None
        self.remote_players = {}

    @property
    def connected(self):
        return self._connected

    def connect(self, host, port, name):
        self.disconnect()
        connection = socket.create_connection((host, port), timeout=3)
        connection.settimeout(None)
        self._socket = connection
        self._connected = True
        if not self._send({"type": "join", "name": name[:16]}):
            self.disconnect()
            raise ConnectionError("無法傳送多人連線加入訊息")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def disconnect(self):
        connection, self._socket = self._socket, None
        self._connected = False
        self.player_id = None
        self.remote_players = {}
        if connection is not None:
            try:
                connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            connection.close()
        if self._reader_thread and self._reader_thread is not threading.current_thread():
            self._reader_thread.join(timeout=1)
        self._reader_thread = None
        while True:
            try:
                self._events.get_nowait()
            except queue.Empty:
                break

    def send_position(self, x, y, color, level):
        if not self._connected:
            return
        self._send({
            "type": "position",
            "x": x,
            "y": y,
            "color": list(color),
            "level": level,
        })

    def _send(self, payload):
        connection = self._socket
        if connection is None:
            return
        encoded = (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")
        try:
            with self._send_lock:
                connection.sendall(encoded)
        except OSError as exc:
            self._connected = False
            self.remote_players = {}
            self._events.put({"type": "error", "message": str(exc)})
            return False
        return True

    def _read_loop(self):
        connection = self._socket
        if connection is None:
            return
        try:
            stream = connection.makefile("r", encoding="utf-8")
            while self._connected:
                line = stream.readline(MAX_MESSAGE_BYTES + 1)
                if not line:
                    break
                if len(line.encode("utf-8")) > MAX_MESSAGE_BYTES:
                    self._events.put({"type": "error", "message": "伺服器訊息超過大小限制"})
                    break
                message = json.loads(line)
                if isinstance(message, dict) and isinstance(message.get("type"), str):
                    self._events.put(message)
            stream.close()
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            if self._connected:
                self._events.put({"type": "error", "message": str(exc)})
        finally:
            self._connected = False
            self.remote_players = {}
            self._events.put({"type": "disconnected"})

    def poll(self):
        events = []
        while True:
            try:
                event = self._events.get_nowait()
            except queue.Empty:
                break
            if event.get("type") == "welcome":
                self.player_id = event.get("id")
            elif event.get("type") == "players":
                self.remote_players = {
                    player["id"]: player
                    for player in event.get("players", [])
                    if player.get("id") != self.player_id and player.get("x") is not None
                }
            elif event.get("type") == "left":
                self.remote_players.pop(event.get("id"), None)
            events.append(event)
        return events


class MultiplayerServer:
    def __init__(self, host="127.0.0.1", port=8765):
        self.host = host
        self.port = port
        self._listener = None
        self._thread = None
        self._stopping = threading.Event()
        self._lock = threading.Lock()
        self._players = {}
        self._connections = {}

    @property
    def address(self):
        if self._listener is None:
            return None
        return self._listener.getsockname()

    def start(self):
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind((self.host, self.port))
        listener.listen()
        listener.settimeout(0.5)
        self._listener = listener
        self.port = listener.getsockname()[1]
        self._thread = threading.Thread(target=self._accept_loop, daemon=True)
        self._thread.start()
        return self.address

    def serve_forever(self):
        self.start()
        print(f"Fairy Online server listening on {self.host}:{self.port}")
        try:
            self._thread.join()
        except KeyboardInterrupt:
            pass
        finally:
            self.stop()

    def stop(self):
        self._stopping.set()
        if self._listener is not None:
            self._listener.close()
            self._listener = None
        with self._lock:
            connections = list(self._connections.values())
            self._connections.clear()
            self._players.clear()
        for connection in connections:
            try:
                connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            connection.close()
        if self._thread and self._thread is not threading.current_thread():
            self._thread.join(timeout=1)
        self._thread = None

    def _accept_loop(self):
        while not self._stopping.is_set():
            listener = self._listener
            if listener is None:
                return
            try:
                connection, _ = listener.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            connection.settimeout(30)
            threading.Thread(target=self._handle, args=(connection,), daemon=True).start()

    def _handle(self, connection):
        player_id = None
        try:
            stream = connection.makefile("r", encoding="utf-8")
            while not self._stopping.is_set():
                line = stream.readline(MAX_MESSAGE_BYTES + 1)
                if not line:
                    break
                if len(line.encode("utf-8")) > MAX_MESSAGE_BYTES:
                    self._send(connection, {"type": "error", "message": "訊息超過大小限制"})
                    break
                message = json.loads(line)
                if not isinstance(message, dict):
                    break
                if player_id is None:
                    if message.get("type") != "join":
                        break
                    player_id = self._join(connection, message.get("name", "旅人"))
                    if player_id is None:
                        break
                elif message.get("type") == "position":
                    self._update_position(player_id, message)
            stream.close()
        except (OSError, UnicodeError, json.JSONDecodeError, socket.timeout):
            pass
        finally:
            if player_id is not None:
                self._leave(player_id)
            try:
                connection.close()
            except OSError:
                pass

    def _join(self, connection, name):
        import uuid
        player_id = uuid.uuid4().hex[:12]
        clean_name = "".join(character for character in str(name) if character.isprintable())[:16] or "旅人"
        with self._lock:
            if len(self._players) >= MAX_PLAYERS:
                self._send(connection, {"type": "error", "message": "伺服器已達玩家上限"})
                return None
            self._send(connection, {"type": "welcome", "id": player_id})
            self._connections[player_id] = connection
            self._players[player_id] = {
                "id": player_id, "name": clean_name,
                "x": None, "y": None, "color": [255, 255, 255], "level": 1,
            }
            self._broadcast_locked({
                "type": "players",
                "players": list(self._players.values()),
            }, exclude=player_id)
        return player_id

    def _update_position(self, player_id, message):
        import math
        from game_data import MAP_H, MAP_W, TILE
        try:
            x, y = float(message["x"]), float(message["y"])
            color = message["color"]
            level = int(message["level"])
            if not math.isfinite(x) or not math.isfinite(y) or not isinstance(color, list):
                return
            if not 0 <= x <= MAP_W * TILE or not 0 <= y <= MAP_H * TILE or len(color) != 3:
                return
            if any(type(channel) is not int or not 0 <= channel <= 255 for channel in color):
                return
            if not 1 <= level <= 999:
                return
        except (KeyError, TypeError, ValueError, OverflowError):
            return
        with self._lock:
            player = self._players.get(player_id)
            if player is None:
                return
            player.update(x=x, y=y, color=color, level=level)
            self._broadcast_locked({"type": "players", "players": list(self._players.values())}, exclude=player_id)

    def _leave(self, player_id):
        with self._lock:
            self._connections.pop(player_id, None)
            existed = self._players.pop(player_id, None)
            if existed:
                self._broadcast_locked({"type": "left", "id": player_id}, exclude=player_id)

    def _broadcast_locked(self, payload, exclude=None):
        for player_id, connection in list(self._connections.items()):
            if player_id == exclude:
                continue
            try:
                self._send(connection, payload)
            except OSError:
                self._connections.pop(player_id, None)
                self._players.pop(player_id, None)

    @staticmethod
    def _send(connection, payload):
        encoded = (json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        connection.sendall(encoded)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Fairy Online multiplayer relay server")
    parser.add_argument("--host", default="127.0.0.1", help="bind address (use 0.0.0.0 for LAN)")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    MultiplayerServer(args.host, args.port).serve_forever()


if __name__ == "__main__":
    main()
