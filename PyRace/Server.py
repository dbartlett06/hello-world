from __future__ import annotations

import json
import random
import re
import socket
import string
import struct
import threading
import time
from dataclasses import dataclass, field
from typing import Any

from race_shared import RaceRoom
from Connect_To_Database import create_user, authenticate_user, get_leaderboard_rows, save_race_result

HOST = "0.0.0.0"
PORT = 5555
TICK_RATE = 30
MAX_PACKET_SIZE = 64 * 1024
MAX_PLAYERS = 8
MAX_LOBBY_SIZE = 8
ALLOWED_MAPS = {"map1", "map2", "map3"}
ALLOWED_COLORS = {"red", "blue", "yellow", "green", "orange"}
USERNAME_RE = re.compile(r"^[A-Za-z0-9_ -]{1,20}$")


@dataclass
class Lobby:
    code: str
    host_id: int
    selected_map: str = "map1"
    player_ids: set[int] = field(default_factory=set)
    room: RaceRoom = field(default_factory=RaceRoom)


lobbies: dict[str, Lobby] = {}
player_lobby: dict[int, str] = {}
player_inputs: dict[int, dict[str, bool]] = {}
player_accounts: dict[int, str] = {}
saved_finish_keys: set[tuple[str, str, float]] = set()
lock = threading.Lock()
next_player_id = 0


def sanitize_username(value: Any, fallback: str) -> str:
    if not isinstance(value, str):
        return fallback
    cleaned = value.strip()[:20]
    if not cleaned:
        return fallback
    if not USERNAME_RE.fullmatch(cleaned):
        return fallback
    return cleaned


def sanitize_map(value: Any) -> str:
    return value if isinstance(value, str) and value in ALLOWED_MAPS else "map1"


def sanitize_color(value: Any) -> str:
    return value if isinstance(value, str) and value in ALLOWED_COLORS else "red"


def sanitize_inputs(value: Any) -> dict[str, bool]:
    if not isinstance(value, dict):
        return {"up": False, "down": False, "left": False, "right": False}
    return {
        "up": bool(value.get("up", False)),
        "down": bool(value.get("down", False)),
        "left": bool(value.get("left", False)),
        "right": bool(value.get("right", False)),
    }


def send_packet(conn: socket.socket, payload: dict[str, Any]) -> None:
    data = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    if len(data) > MAX_PACKET_SIZE:
        payload = {"type": "error", "message": "Response too large"}
        data = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    conn.sendall(struct.pack("!I", len(data)) + data)


def recv_exact(conn: socket.socket, size: int) -> bytes:
    buffer = b""
    while len(buffer) < size:
        chunk = conn.recv(size - len(buffer))
        if not chunk:
            raise ConnectionError("Client disconnected")
        buffer += chunk
    return buffer


def recv_packet(conn: socket.socket) -> dict[str, Any]:
    raw_len = recv_exact(conn, 4)
    packet_len = struct.unpack("!I", raw_len)[0]
    if packet_len <= 0 or packet_len > MAX_PACKET_SIZE:
        raise ValueError("Invalid packet length")
    payload = recv_exact(conn, packet_len)
    decoded = json.loads(payload.decode("utf-8"))
    if not isinstance(decoded, dict):
        raise ValueError("Expected object packet")
    return decoded


def generate_lobby_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = "".join(random.choice(alphabet) for _ in range(4))
        if code not in lobbies:
            return code


def get_lobby_for_player(player_id: int) -> Lobby | None:
    code = player_lobby.get(player_id)
    if not code:
        return None
    return lobbies.get(code)


def ensure_player_record(lobby: Lobby, player_id: int, username: str, color_name: str) -> None:
    if player_id not in lobby.room.players:
        lobby.room.add_player(player_id, username, color_name)
    lobby.room.players[player_id].username = username
    lobby.room.players[player_id].color_name = color_name
    lobby.room.players[player_id].joined_race = False


def cleanup_lobby_if_empty(lobby: Lobby) -> None:
    if not lobby.player_ids and lobby.code in lobbies:
        del lobbies[lobby.code]


def remove_player_from_lobby(player_id: int) -> None:
    lobby = get_lobby_for_player(player_id)
    if lobby is None:
        return

    lobby.player_ids.discard(player_id)
    player_lobby.pop(player_id, None)
    player_inputs.pop(player_id, None)
    lobby.room.remove_player(player_id)

    if lobby.host_id == player_id and lobby.player_ids:
        lobby.host_id = min(lobby.player_ids)

    cleanup_lobby_if_empty(lobby)


def reset_room_if_no_active_racers(lobby: Lobby) -> None:
    active = [p for p in lobby.room.players.values() if p.joined_race]
    if active:
        return
    lobby.room.phase = "waiting"
    lobby.room.countdown_remaining = 3.0
    lobby.room.race_elapsed = 0.0
    lobby.room.finish_order = []


def build_lobby_state(player_id: int, lobby: Lobby | None) -> dict[str, Any]:
    if lobby is None:
        return {
            "type": "lobby_state",
            "in_lobby": False,
        }

    players = []
    for pid in sorted(lobby.player_ids):
        car = lobby.room.players.get(pid)
        players.append({
            "player_id": pid,
            "username": car.username if car else f"Player {pid + 1}",
            "color_name": car.color_name if car else "red",
            "in_race": bool(car.joined_race) if car else False,
            "finished": bool(car.finished) if car else False,
        })

    local_car = lobby.room.players.get(player_id)
    player_in_race = bool(local_car and local_car.joined_race)
    race_active = lobby.room.phase in {"countdown", "racing", "finished"}

    return {
        "type": "lobby_state",
        "in_lobby": True,
        "lobby_code": lobby.code,
        "host_id": lobby.host_id,
        "is_host": player_id == lobby.host_id,
        "selected_map": lobby.selected_map,
        "players": players,
        "player_in_race": player_in_race,
        "race_started": race_active,
        "phase": lobby.room.phase,
        "race_snapshot": lobby.room.snapshot(player_id) if player_id in lobby.room.players else None,
    }


def start_lobby_race(lobby: Lobby) -> None:
    lobby.room.selected_map = lobby.selected_map
    for pid in sorted(lobby.player_ids):
        car = lobby.room.players.get(pid)
        if car is None:
            continue
        lobby.room.players[pid].joined_race = False
    for pid in sorted(lobby.player_ids):
        lobby.room.join_race(pid, lobby.selected_map)
        player_inputs[pid] = {"up": False, "down": False, "left": False, "right": False}


def maybe_save_results(lobby: Lobby) -> None:
    for car in lobby.room.players.values():
        if not car.finished or car.finish_time is None:
            continue
        username = player_accounts.get(car.player_id)
        if not username:
            continue
        key = (username, lobby.room.selected_map, float(car.finish_time))
        if key in saved_finish_keys:
            continue
        if save_race_result(username, lobby.room.selected_map, float(car.finish_time)):
            saved_finish_keys.add(key)


def game_loop() -> None:
    tick_time = 1.0 / TICK_RATE
    while True:
        start = time.time()
        with lock:
            for lobby in list(lobbies.values()):
                relevant_inputs = {pid: player_inputs.get(pid, {}) for pid in lobby.player_ids}
                lobby.room.tick(tick_time, relevant_inputs)
                maybe_save_results(lobby)
        elapsed = time.time() - start
        time.sleep(max(0.0, tick_time - elapsed))


def handle_client(conn: socket.socket, addr: tuple[str, int], player_id: int) -> None:
    print(f"Connected to {addr} as player {player_id}")
    conn.settimeout(None)
    try:
        send_packet(conn, {"type": "welcome", "player_id": player_id})

        while True:
            request = recv_packet(conn)
            response: dict[str, Any]

            with lock:
                msg_type = request.get("type")

                if msg_type == "signup":
                    username = sanitize_username(request.get("username"), "")
                    password = request.get("password", "")
                    if not username or not isinstance(password, str) or not password:
                        response = {"type": "signup_result", "success": False, "message": "Invalid signup details"}
                    else:
                        ok, message = create_user(username, password)
                        if ok:
                            player_accounts[player_id] = username
                        response = {"type": "signup_result", "success": ok, "message": message}

                elif msg_type == "login":
                    username = sanitize_username(request.get("username"), "")
                    password = request.get("password", "")
                    if not username or not isinstance(password, str) or not password:
                        response = {"type": "login_result", "success": False, "message": "Invalid login details"}
                    else:
                        ok = authenticate_user(username, password)
                        if ok:
                            player_accounts[player_id] = username
                            response = {"type": "login_result", "success": True, "message": "Login successful"}
                        else:
                            response = {"type": "login_result", "success": False, "message": "Invalid login"}

                elif msg_type == "get_leaderboard":
                    map_name = sanitize_map(request.get("map_name"))
                    limit = int(request.get("limit", 10))
                    rows = get_leaderboard_rows(map_name, limit)
                    response = {"type": "leaderboard_result", "rows": rows or []}

                elif msg_type == "create_lobby":
                    username = player_accounts.get(player_id) or sanitize_username(request.get("username"), f"Player {player_id + 1}")
                    color_name = sanitize_color(request.get("color_name"))
                    remove_player_from_lobby(player_id)
                    code = generate_lobby_code()
                    lobby = Lobby(code=code, host_id=player_id)
                    lobby.player_ids.add(player_id)
                    ensure_player_record(lobby, player_id, username, color_name)
                    lobbies[code] = lobby
                    player_lobby[player_id] = code
                    response = build_lobby_state(player_id, lobby)

                elif msg_type == "join_lobby":
                    username = player_accounts.get(player_id) or sanitize_username(request.get("username"), f"Player {player_id + 1}")
                    color_name = sanitize_color(request.get("color_name"))
                    code = str(request.get("lobby_code", "")).strip().upper()[:6]
                    lobby = lobbies.get(code)
                    if lobby is None:
                        response = {"type": "error", "message": "Lobby not found"}
                    elif len(lobby.player_ids) >= MAX_LOBBY_SIZE:
                        response = {"type": "error", "message": "Lobby is full"}
                    else:
                        remove_player_from_lobby(player_id)
                        lobby.player_ids.add(player_id)
                        ensure_player_record(lobby, player_id, username, color_name)
                        player_lobby[player_id] = code
                        response = build_lobby_state(player_id, lobby)

                elif msg_type == "get_lobby_state":
                    response = build_lobby_state(player_id, get_lobby_for_player(player_id))

                elif msg_type == "set_lobby_options":
                    lobby = get_lobby_for_player(player_id)
                    if lobby is None:
                        response = {"type": "error", "message": "Join a lobby first"}
                    else:
                        if "color_name" in request and player_id in lobby.room.players:
                            lobby.room.players[player_id].color_name = sanitize_color(request.get("color_name"))
                        if "selected_map" in request and player_id == lobby.host_id:
                            lobby.selected_map = sanitize_map(request.get("selected_map"))
                        response = build_lobby_state(player_id, lobby)

                elif msg_type == "start_lobby_race":
                    lobby = get_lobby_for_player(player_id)
                    if lobby is None:
                        response = {"type": "error", "message": "Join a lobby first"}
                    elif player_id != lobby.host_id:
                        response = {"type": "error", "message": "Only the host can start the race"}
                    else:
                        start_lobby_race(lobby)
                        response = build_lobby_state(player_id, lobby)

                elif msg_type == "leave_race":
                    lobby = get_lobby_for_player(player_id)
                    if lobby is None:
                        response = build_lobby_state(player_id, None)
                    else:
                        car = lobby.room.players.get(player_id)
                        if car is not None:
                            car.joined_race = False
                            car.speed = 0.0
                        player_inputs.pop(player_id, None)
                        reset_room_if_no_active_racers(lobby)
                        response = build_lobby_state(player_id, lobby)

                elif msg_type == "leave_lobby":
                    remove_player_from_lobby(player_id)
                    response = build_lobby_state(player_id, None)

                elif msg_type == "input":
                    lobby = get_lobby_for_player(player_id)
                    if lobby is None or player_id not in lobby.room.players:
                        response = {"type": "error", "message": "Join a lobby first"}
                    else:
                        player_inputs[player_id] = sanitize_inputs(request.get("inputs"))
                        response = lobby.room.snapshot(player_id)

                elif msg_type == "disconnect":
                    remove_player_from_lobby(player_id)
                    player_accounts.pop(player_id, None)
                    response = {"type": "bye"}
                    send_packet(conn, response)
                    break

                else:
                    response = {"type": "error", "message": "Unknown packet type"}

            send_packet(conn, response)

    except Exception as exc:
        print(f"Player {player_id} disconnected: {exc}")
    finally:
        with lock:
            remove_player_from_lobby(player_id)
            player_accounts.pop(player_id, None)
        conn.close()


def main() -> None:
    global next_player_id
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(MAX_PLAYERS)
    print(f"PyRace server listening on {HOST}:{PORT}")

    threading.Thread(target=game_loop, daemon=True).start()

    while True:
        conn, addr = server.accept()
        with lock:
            player_id = next_player_id
            next_player_id += 1
        threading.Thread(target=handle_client, args=(conn, addr, player_id), daemon=True).start()


if __name__ == "__main__":
    main()