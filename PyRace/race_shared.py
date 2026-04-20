from __future__ import annotations

import math
import os
from dataclasses import dataclass, asdict
from typing import Dict

from PIL import Image


@dataclass
class CarState:
    player_id: int
    username: str
    color_name: str = "red"
    x: float = 0.0
    y: float = 0.0
    angle: float = 0.0
    speed: float = 0.0
    laps: int = 0
    finished: bool = False
    finish_time: float | None = None
    current_checkpoint: int = 0
    passed_top_checkpoint: bool = False
    joined_race: bool = False

    lap_start_time: float = 0.0
    last_lap_time: float | None = None
    best_lap_time: float | None = None

    def to_dict(self) -> dict:
        return asdict(self)


class RaceRoom:
    WORLD_WIDTH = 3000
    WORLD_HEIGHT = 2000
    CENTER_X = WORLD_WIDTH // 2
    CENTER_Y = WORLD_HEIGHT // 2
    OUTER_A, OUTER_B = 900, 550
    INNER_A, INNER_B = 650, 350
    MAX_SPEED = 8
    MAX_LAPS = 3
    ALLOWED_MAPS = {"map1", "map2", "map3"}

    CAR_LENGTH = 60
    FRONT_BUMPER_OFFSET = 24
    CHECKPOINT_PADDING_X = 14
    CHECKPOINT_PADDING_Y = 14

    def __init__(self) -> None:
        self.selected_map = "map1"
        self.phase = "waiting"
        self.players: Dict[int, CarState] = {}
        self.countdown_remaining = 3.0
        self.race_elapsed = 0.0
        self.finish_order: list[int] = []

        self._map2_track_image = None
        self._map3_track_image = None
        self._load_track_masks()

    def _load_track_masks(self) -> None:
        base_dir = os.path.dirname(__file__)

        try:
            path = os.path.join(base_dir, "assets", "Track.png")
            self._map2_track_image = Image.open(path).convert("RGB")
        except Exception:
            self._map2_track_image = None

        try:
            path = os.path.join(base_dir, "assets", "Track_2.png")
            self._map3_track_image = Image.open(path).convert("RGB")
        except Exception:
            self._map3_track_image = None

    def _spawn_points(self) -> list[tuple[float, float]]:
        if self.selected_map == "map2":
            # Start/finish roughly at x=946..961, y=1684..1867
            # Spawn slightly left of the line, facing right
            return [
                (900, 1715),
                (900, 1760),
                (840, 1715),
                (840, 1760),
                (780, 1715),
                (780, 1760),
                (720, 1715),
                (720, 1760),
            ]

        if self.selected_map == "map3":
            # Start/finish roughly at x=1463..1478, y=94..300
            # Spawn slightly right of the line, facing left
            return [
                (1525, 150),
                (1525, 205),
                (1585, 150),
                (1585, 205),
                (1645, 150),
                (1645, 205),
                (1705, 150),
                (1705, 205),
            ]

        # Map 1 oval track
        length = self.INNER_A * 0.31
        start_line_x = self.CENTER_X
        start_line_y = self.CENTER_Y + self.INNER_B + length / 2

        # Spawn below the bottom start area, facing up
        return [
            (start_line_x - 50, start_line_y - 35),
            (start_line_x - 50, start_line_y + 35),
            (start_line_x - 110, start_line_y - 35),
            (start_line_x - 110, start_line_y + 35),
            (start_line_x - 170, start_line_y - 35),
            (start_line_x - 170, start_line_y + 35),
            (start_line_x - 230, start_line_y - 35),
            (start_line_x - 230, start_line_y + 35),
        ]

    def _spawn_angle(self) -> float:
        if self.selected_map == "map2":
            return 0.0
        if self.selected_map == "map3":
            return 180.0
        return 0.0

    def add_player(self, player_id: int, username: str, color_name: str) -> CarState:
        spawn_points = self._spawn_points()
        spawn_x, spawn_y = spawn_points[player_id % len(spawn_points)]
        car = CarState(
            player_id=player_id,
            username=username or f"Player {player_id + 1}",
            color_name=color_name,
            x=spawn_x,
            y=spawn_y,
            angle=self._spawn_angle(),
        )
        self.players[player_id] = car
        return car

    def remove_player(self, player_id: int) -> None:
        self.players.pop(player_id, None)
        self.finish_order = [pid for pid in self.finish_order if pid != player_id]

        joined_count = sum(1 for p in self.players.values() if p.joined_race)
        if joined_count == 0:
            self.phase = "waiting"
            self.countdown_remaining = 3.0
            self.race_elapsed = 0.0
            self.finish_order = []

    def join_race(self, player_id: int, selected_map: str | None = None) -> None:
        if player_id not in self.players:
            return

        if selected_map in self.ALLOWED_MAPS:
            self.selected_map = selected_map

        car = self.players[player_id]
        car.joined_race = True

        self.phase = "countdown"
        self.countdown_remaining = 3.0
        self.race_elapsed = 0.0
        self.finish_order = []

        active = [p for p in self.players.values() if p.joined_race]
        spawn_points = self._spawn_points()

        for index, p in enumerate(active):
            spawn_x, spawn_y = spawn_points[index % len(spawn_points)]
            p.x = spawn_x
            p.y = spawn_y
            p.angle = self._spawn_angle()
            p.speed = 0.0
            p.laps = 0
            p.finished = False
            p.finish_time = None
            p.current_checkpoint = 0
            p.passed_top_checkpoint = False
            p.lap_start_time = 0.0
            p.last_lap_time = None
            p.best_lap_time = None

    def _map2_finish_rect(self) -> tuple[float, float, float, float]:
        return (946, 1684, 15, 183)

    def _map2_checkpoint1_rect(self) -> tuple[float, float, float, float]:
        return (1875, 200, 15, 200)

    def _map2_checkpoint2_rect(self) -> tuple[float, float, float, float]:
        return (780, 117, 15, 200)

    def _map3_finish_rect(self) -> tuple[float, float, float, float]:
        return (1463, 94, 15, 206)

    def _map3_checkpoint1_rect(self) -> tuple[float, float, float, float]:
        return (800, 1705, 15, 203)

    def _map3_checkpoint2_rect(self) -> tuple[float, float, float, float]:
        return (720, 743, 15, 202)

    def _is_track_pixel(self, image: Image.Image | None, x: float, y: float) -> bool:
        if image is None:
            return 0 <= x <= self.WORLD_WIDTH and 0 <= y <= self.WORLD_HEIGHT

        ix = int(x)
        iy = int(y)
        if not (0 <= ix < self.WORLD_WIDTH and 0 <= iy < self.WORLD_HEIGHT):
            return False

        r, g, b = image.getpixel((ix, iy))
        brightness = (r + g + b) / 3
        channel_spread = max(r, g, b) - min(r, g, b)

        return brightness >= 70 and channel_spread <= 35

    def on_track(self, x: float, y: float) -> bool:
        if self.selected_map == "map2":
            return self._is_track_pixel(self._map2_track_image, x, y)

        if self.selected_map == "map3":
            return self._is_track_pixel(self._map3_track_image, x, y)

        if self.selected_map != "map1":
            return 0 <= x <= self.WORLD_WIDTH and 0 <= y <= self.WORLD_HEIGHT

        outer = ((x - self.CENTER_X) ** 2 / self.OUTER_A ** 2 +
                 (y - self.CENTER_Y) ** 2 / self.OUTER_B ** 2)
        inner = ((x - self.CENTER_X) ** 2 / self.INNER_A ** 2 +
                 (y - self.CENTER_Y) ** 2 / self.INNER_B ** 2)
        return outer <= 1 and inner >= 1

    def _bottom_checkpoint_rect(self) -> tuple[float, float, float, float]:
        thickness = 15
        length = self.INNER_A * 0.31
        return (
            self.CENTER_X - thickness / 2,
            self.CENTER_Y + self.INNER_B,
            thickness,
            length,
        )

    def _top_checkpoint_rect(self) -> tuple[float, float, float, float]:
        thickness = 15
        length = self.INNER_A * 0.31
        return (
            self.CENTER_X - thickness / 2,
            self.CENTER_Y - self.INNER_B - length,
            thickness,
            length,
        )

    @staticmethod
    def _point_in_rect(x: float, y: float, rect: tuple[float, float, float, float]) -> bool:
        rx, ry, rw, rh = rect
        return rx <= x <= rx + rw and ry <= y <= ry + rh

    def _expanded_rect(
        self,
        rect: tuple[float, float, float, float],
        pad_x: float | None = None,
        pad_y: float | None = None,
    ) -> tuple[float, float, float, float]:
        if pad_x is None:
            pad_x = self.CHECKPOINT_PADDING_X
        if pad_y is None:
            pad_y = self.CHECKPOINT_PADDING_Y

        rx, ry, rw, rh = rect
        return (
            rx - pad_x,
            ry - pad_y,
            rw + pad_x * 2,
            rh + pad_y * 2,
        )

    def _front_bumper_point(self, x: float, y: float, angle: float) -> tuple[float, float]:
        bx = x + math.cos(math.radians(angle)) * self.FRONT_BUMPER_OFFSET
        by = y - math.sin(math.radians(angle)) * self.FRONT_BUMPER_OFFSET
        return bx, by

    def _path_hits_rect_with_bumper(
        self,
        old_x: float,
        old_y: float,
        new_x: float,
        new_y: float,
        angle: float,
        rect: tuple[float, float, float, float],
        samples: int = 14,
    ) -> bool:
        expanded = self._expanded_rect(rect)

        old_bx, old_by = self._front_bumper_point(old_x, old_y, angle)
        new_bx, new_by = self._front_bumper_point(new_x, new_y, angle)

        if self._point_in_rect(old_bx, old_by, expanded) or self._point_in_rect(new_bx, new_by, expanded):
            return True

        for i in range(1, samples):
            t = i / samples
            px = old_bx + (new_bx - old_bx) * t
            py = old_by + (new_by - old_by) * t
            if self._point_in_rect(px, py, expanded):
                return True

        return False

    def _complete_lap(self, car: CarState) -> None:
        lap_time = self.race_elapsed - car.lap_start_time
        car.last_lap_time = lap_time

        if car.best_lap_time is None or lap_time < car.best_lap_time:
            car.best_lap_time = lap_time

        car.lap_start_time = self.race_elapsed
        car.laps += 1
        car.current_checkpoint = 0
        car.passed_top_checkpoint = False

        if car.laps >= self.MAX_LAPS:
            car.finished = True
            car.finish_time = self.race_elapsed
            if car.player_id not in self.finish_order:
                self.finish_order.append(car.player_id)

    def _hits_checkpoint(
        self,
        car: CarState,
        old_x: float,
        old_y: float,
        new_x: float,
        new_y: float,
        rect: tuple[float, float, float, float],
    ) -> bool:
        return self._path_hits_rect_with_bumper(
            old_x,
            old_y,
            new_x,
            new_y,
            car.angle,
            rect,
        )

    def _update_laps(self, car: CarState, old_x: float, old_y: float, new_x: float, new_y: float) -> None:
        if car.finished:
            return

        if self.selected_map == "map1":
            if self._hits_checkpoint(car, old_x, old_y, new_x, new_y, self._top_checkpoint_rect()):
                car.passed_top_checkpoint = True
                car.current_checkpoint = 1

            if self._hits_checkpoint(car, old_x, old_y, new_x, new_y, self._bottom_checkpoint_rect()):
                if car.passed_top_checkpoint:
                    self._complete_lap(car)

        elif self.selected_map == "map2":
            if self._hits_checkpoint(car, old_x, old_y, new_x, new_y, self._map2_checkpoint1_rect()):
                if car.current_checkpoint < 1:
                    car.current_checkpoint = 1

            elif self._hits_checkpoint(car, old_x, old_y, new_x, new_y, self._map2_checkpoint2_rect()):
                if car.current_checkpoint == 1:
                    car.current_checkpoint = 2

            elif self._hits_checkpoint(car, old_x, old_y, new_x, new_y, self._map2_finish_rect()):
                if car.current_checkpoint == 2:
                    self._complete_lap(car)

        elif self.selected_map == "map3":
            if self._hits_checkpoint(car, old_x, old_y, new_x, new_y, self._map3_checkpoint1_rect()):
                if car.current_checkpoint < 1:
                    car.current_checkpoint = 1

            elif self._hits_checkpoint(car, old_x, old_y, new_x, new_y, self._map3_checkpoint2_rect()):
                if car.current_checkpoint == 1:
                    car.current_checkpoint = 2

            elif self._hits_checkpoint(car, old_x, old_y, new_x, new_y, self._map3_finish_rect()):
                if car.current_checkpoint == 2:
                    self._complete_lap(car)

    def _apply_input(self, car: CarState, inputs: dict, dt: float) -> None:
        if self.phase != "racing" or car.finished or not car.joined_race:
            return

        accel = 12.0
        brake = 12.0
        friction = 0.94
        turn_rate = 170.0

        if inputs.get("up"):
            car.speed += accel * dt
        elif inputs.get("down"):
            car.speed -= brake * dt
        else:
            car.speed *= friction

        car.speed = max(-4.0, min(self.MAX_SPEED, car.speed))

        if abs(car.speed) > 0.2:
            if inputs.get("left"):
                car.angle += turn_rate * dt
            if inputs.get("right"):
                car.angle -= turn_rate * dt

        old_x = car.x
        old_y = car.y

        new_x = car.x + math.cos(math.radians(car.angle)) * car.speed * 60 * dt
        new_y = car.y - math.sin(math.radians(car.angle)) * car.speed * 60 * dt

        if self.on_track(new_x, new_y):
            car.x = new_x
            car.y = new_y
        else:
            car.speed *= 0.30

        self._update_laps(car, old_x, old_y, car.x, car.y)

    def tick(self, dt: float, player_inputs: Dict[int, dict]) -> None:
        active = [p for p in self.players.values() if p.joined_race]

        if self.phase == "countdown":
            self.countdown_remaining -= dt
            if self.countdown_remaining <= 0:
                self.phase = "racing"
                self.countdown_remaining = 0.0
                for p in active:
                    p.lap_start_time = 0.0

        elif self.phase == "racing":
            self.race_elapsed += dt

            for player_id, car in self.players.items():
                self._apply_input(car, player_inputs.get(player_id, {}), dt)

            if active and all(p.finished for p in active):
                self.phase = "finished"

    def snapshot(self, local_player_id: int) -> dict:
        return {
            "type": "state",
            "local_player_id": local_player_id,
            "selected_map": self.selected_map,
            "phase": self.phase,
            "countdown_remaining": self.countdown_remaining,
            "race_elapsed": self.race_elapsed,
            "max_laps": self.MAX_LAPS,
            "finish_order": self.finish_order[:],
            "players": {str(pid): car.to_dict() for pid, car in self.players.items()},
        }