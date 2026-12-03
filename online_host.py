"""Base de hospedagem online para Super Copa Pixel.

Servidor TCP com salas, codigo de acesso e relay JSON por jogador.
A partida atual ainda precisa ligar seus estados de jogo a este transporte.
"""
import json
import socket
import threading
import secrets
import time


class OnlineHost:
    def __init__(self, host="0.0.0.0", port=47821, max_players=2):
        self.host = host
        self.port = int(port)
        self.max_players = int(max_players)
        self.code = secrets.token_hex(3).upper()
        self.server = None
        self.clients = {}
        self.lock = threading.RLock()
        self.running = False

    def start(self):
        if self.running:
            return self.code
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind((self.host, self.port))
        self.server.listen(self.max_players)
        self.server.settimeout(1.0)
        self.running = True
        threading.Thread(target=self._accept, daemon=True).start()
        return self.code

    @staticmethod
    def _send(conn, payload):
        data = (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")
        conn.sendall(data)

    def _accept(self):
        while self.running:
            try:
                conn, addr = self.server.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._client, args=(conn, addr), daemon=True).start()

    def _client(self, conn, addr):
        player_id = secrets.token_hex(4)
        try:
            stream = conn.makefile("r", encoding="utf-8")
            first = json.loads(stream.readline() or "{}")
            if first.get("type") != "join" or first.get("code") != self.code:
                self._send(conn, {"type": "error", "message": "Codigo de sala invalido"})
                return
            with self.lock:
                if len(self.clients) >= self.max_players:
                    self._send(conn, {"type": "error", "message": "Sala cheia"})
                    return
                self.clients[player_id] = (conn, addr)
                count = len(self.clients)
            self._send(conn, {"type": "joined", "player_id": player_id, "players": count})
            for line in stream:
                try:
                    packet = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if packet.get("type") not in ("state", "event", "ping"):
                    continue
                packet["player_id"] = player_id
                if packet.get("type") == "ping":
                    self._send(conn, {"type": "pong", "time": time.time()})
                else:
                    self._broadcast(packet, exclude=player_id)
        except (OSError, ValueError, ConnectionError):
            pass
        finally:
            with self.lock:
                self.clients.pop(player_id, None)
            try:
                conn.close()
            except OSError:
                pass
            self._broadcast({"type": "player_left", "player_id": player_id})

    def _broadcast(self, payload, exclude=None):
        data = (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")
        with self.lock:
            for pid, (conn, _addr) in list(self.clients.items()):
                if pid == exclude:
                    continue
                try:
                    conn.sendall(data)
                except OSError:
                    self.clients.pop(pid, None)

    def stop(self):
        self.running = False
        if self.server:
            try:
                self.server.close()
            except OSError:
                pass
        with self.lock:
            for conn, _addr in self.clients.values():
                try:
                    conn.close()
                except OSError:
                    pass
            self.clients.clear()
