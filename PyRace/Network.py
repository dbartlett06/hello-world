from __future__ import annotations

import json
import socket
import struct
from typing import Any


MAX_PACKET_SIZE = 64 * 1024
ALLOWED_MAPS = {"map1", "map2", "map3"}
ALLOWED_COLORS = {"red", "blue", "yellow", "green", "orange"}


class Network:

    def __init__(self, server: str, port: int = 5555):
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.client.settimeout(3)
        self.server = server
        self.port = port
        self.addr = (self.server, self.port)
        self.player_id = None
        self.connected = False
        self.connect()

    def _send_packet(self, payload: dict[str, Any]) -> None:
        data = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        if len(data) > MAX_PACKET_SIZE:
            raise ValueError("Packet too large")
        header = struct.pack("!I", len(data))
        self.client.sendall(header + data)

    def _recv_exact(self, size: int) -> bytes:
        buffer = b""
        while len(buffer) < size:
            chunk = self.client.recv(size - len(buffer))
            if not chunk:
                raise ConnectionError("Socket closed while receiving data")
            buffer += chunk
        return buffer

    def _recv_packet(self) -> dict[str, Any]:
        raw_len = self._recv_exact(4)
        packet_len = struct.unpack("!I", raw_len)[0]
        if packet_len <= 0 or packet_len > MAX_PACKET_SIZE:
            raise ValueError("Invalid packet length")
        payload = self._recv_exact(packet_len)
        decoded = json.loads(payload.decode("utf-8"))
        if not isinstance(decoded, dict):
            raise ValueError("Expected object packet")
        return decoded

    def connect(self) -> dict[str, Any]:
        try:
            self.client.connect(self.addr)
            self.connected = True
            welcome = self._recv_packet()
            self.player_id = welcome.get("player_id")
            return welcome
        except Exception as e:
            print(f"Failed to connect to server at {self.server}:{self.port}")
            raise e

    def request(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.connected:
            raise ConnectionError("Not connected to server")
        self._send_packet(payload)
        response = self._recv_packet()
        if response.get("type") == "error":
            raise RuntimeError(response.get("message", "Server error"))
        return response

    def signup(self, username: str, password: str) -> dict[str, Any]:
        return self.request({
            "type": "signup",
            "username": (username or "").strip()[:20],
            "password": password or "",
        })

    def login(self, username: str, password: str) -> dict[str, Any]:
        return self.request({
            "type": "login",
            "username": (username or "").strip()[:20],
            "password": password or "",
        })

    def get_leaderboard(self, map_name: str, limit: int = 10) -> dict[str, Any]:
        safe_map = map_name if map_name in ALLOWED_MAPS else "map1"
        return self.request({
            "type": "get_leaderboard",
            "map_name": safe_map,
            "limit": int(limit),
        })

    def create_lobby(self, username: str, color_name: str) -> dict[str, Any]:
        safe_color = color_name if color_name in ALLOWED_COLORS else "red"
        safe_username = (username or "Player").strip()[:20]
        return self.request({
            "type": "create_lobby",
            "username": safe_username,
            "color_name": safe_color,
        })

    def join_lobby(self, lobby_code: str, username: str, color_name: str) -> dict[str, Any]:
        safe_color = color_name if color_name in ALLOWED_COLORS else "red"
        safe_username = (username or "Player").strip()[:20]
        return self.request({
            "type": "join_lobby",
            "lobby_code": (lobby_code or "").strip().upper()[:8],
            "username": safe_username,
            "color_name": safe_color,
        })

    def leave_lobby(self) -> dict[str, Any]:
        return self.request({"type": "leave_lobby"})

    def get_lobby_state(self) -> dict[str, Any]:
        return self.request({"type": "get_lobby_state"})

    def set_lobby_options(self, selected_map: str | None = None, color_name: str | None = None) -> dict[str, Any]:
        payload: dict[str, Any] = {"type": "set_lobby_options"}
        if selected_map is not None:
            payload["selected_map"] = selected_map if selected_map in ALLOWED_MAPS else "map1"
        if color_name is not None:
            payload["color_name"] = color_name if color_name in ALLOWED_COLORS else "red"
        return self.request(payload)

    def start_lobby_race(self) -> dict[str, Any]:
        return self.request({"type": "start_lobby_race"})

    def leave_race(self) -> dict[str, Any]:
        return self.request({"type": "leave_race"})

    def send_input(self, inputs: dict[str, bool]) -> dict[str, Any]:
        sanitized = {
            "up": bool(inputs.get("up", False)),
            "down": bool(inputs.get("down", False)),
            "left": bool(inputs.get("left", False)),
            "right": bool(inputs.get("right", False)),
        }
        return self.request({"type": "input", "inputs": sanitized})

    def close(self) -> None:
        try:
            if self.connected:
                self.request({"type": "disconnect"})
        except Exception:
            pass
        try:
            self.client.close()
        finally:
            self.connected = False