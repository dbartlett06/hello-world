from __future__ import annotations

import math
import os
import pygame

BASE_DIR = os.path.dirname(__file__)
ASSETS_DIR = os.path.join(BASE_DIR, "assets")


def asset_path(filename: str) -> str:
    return os.path.join(ASSETS_DIR, filename)


class GameScreen:
    def __init__(self, screen):
        self.screen = screen
        self.WIDTH, self.HEIGHT = screen.get_size()

        self.WORLD_WIDTH = 3000
        self.WORLD_HEIGHT = 2000
        self.CENTER_X = self.WORLD_WIDTH // 2
        self.CENTER_Y = self.WORLD_HEIGHT // 2
        self.OUTER_A, self.OUTER_B = 900, 550
        self.INNER_A, self.INNER_B = 650, 350

        self.WHITE = (255, 255, 255)
        self.GRAY = (180, 180, 180)
        self.GREEN = (0, 150, 0)
        self.BLACK = (0, 0, 0)
        self.BLUE = (50, 50, 220)
        self.PASSED_GREEN = (50, 220, 50)

        self.map2_img = pygame.image.load(asset_path("Track.png")).convert()
        self.map3_img = pygame.image.load(asset_path("Track_2.png")).convert()
        self.map2_img = pygame.transform.scale(self.map2_img, (self.WORLD_WIDTH, self.WORLD_HEIGHT))
        self.map3_img = pygame.transform.scale(self.map3_img, (self.WORLD_WIDTH, self.WORLD_HEIGHT))

        self.car_sprites = {
            "red": self._load_car("Red_Car.png"),
            "blue": self._load_car("Blue_Car.png"),
            "yellow": self._load_car("Yellow_Car.png"),
            "green": self._load_car("Green_Car.png"),
            "orange": self._load_car("Orange_Car.png"),
        }

        self.MINIMAP_SIZE = 200
        self.minimap_scale_x = self.MINIMAP_SIZE / self.WORLD_WIDTH
        self.minimap_scale_y = self.MINIMAP_SIZE / self.WORLD_HEIGHT
        self.camera_x = 0
        self.camera_y = 0

        self.font = pygame.font.SysFont(None, 36)
        self.big_font = pygame.font.SysFont(None, 100)
        self.small_font = pygame.font.SysFont(None, 28)
        self._saved_finish_times = set()

    def _load_car(self, filename: str) -> pygame.Surface:
        sprite_sheet = pygame.image.load(asset_path(filename)).convert_alpha()
        sprite = sprite_sheet.subsurface((0, 0, 240, 220))
        return pygame.transform.scale(sprite, (60, 60))

    def _input_state(self) -> dict[str, bool]:
        keys = pygame.key.get_pressed()
        return {
            "up": keys[pygame.K_UP],
            "down": keys[pygame.K_DOWN],
            "left": keys[pygame.K_LEFT],
            "right": keys[pygame.K_RIGHT],
        }

    def handle_event(self, event, state):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if state.network:
                try:
                    lobby_state = state.network.leave_race()
                    state.lobby_state = lobby_state
                    state.lobby_code = lobby_state.get("lobby_code", state.lobby_code)
                    state.in_lobby = lobby_state.get("in_lobby", False)
                except Exception as e:
                    print("Could not leave race:", e)

            state.current_screen = "lobby_room" if state.in_lobby else "main_menu"
            state.joined_race = False

    def update(self, state):
        if not state.network or not state.joined_race:
            return

        try:
            snapshot = state.network.send_input(self._input_state())
            state.server_snapshot = snapshot
            state.players = snapshot.get("players", {})
            state.local_player_id = snapshot.get("local_player_id", state.local_player_id)
            state.selected_map = snapshot.get("selected_map", state.selected_map)
        except Exception as e:
            print("Network error:", e)
            return

        local_player = state.players.get(str(state.local_player_id))
        if local_player:
            self.camera_x = local_player["x"] - self.WIDTH // 2
            self.camera_y = local_player["y"] - self.HEIGHT // 2
            self.camera_x = max(0, min(self.WORLD_WIDTH - self.WIDTH, self.camera_x))
            self.camera_y = max(0, min(self.WORLD_HEIGHT - self.HEIGHT, self.camera_y))

    def _format_time(self, seconds) -> str:
        if seconds is None:
            return "--:--.--"
        minutes = int(seconds // 60)
        secs = seconds % 60
        return f"{minutes:02}:{secs:05.2f}"

    def _draw_map1_world(self, state):
        self.screen.fill(self.GREEN)
        pygame.draw.ellipse(self.screen, self.GRAY, (self.CENTER_X - self.OUTER_A - self.camera_x, self.CENTER_Y - self.OUTER_B - self.camera_y, self.OUTER_A * 2, self.OUTER_B * 2))
        pygame.draw.ellipse(self.screen, self.GREEN, (self.CENTER_X - self.INNER_A - self.camera_x, self.CENTER_Y - self.INNER_B - self.camera_y, self.INNER_A * 2, self.INNER_B * 2))
        thickness = 15
        length = self.INNER_A * 0.31
        local_player = state.players.get(str(state.local_player_id), {})
        passed_top = local_player.get("passed_top_checkpoint", False)
        bottom_color = self.PASSED_GREEN if passed_top else self.WHITE
        top_color = self.PASSED_GREEN if passed_top else self.BLUE
        checkpoints = [pygame.Rect(self.CENTER_X - thickness // 2, self.CENTER_Y + self.INNER_B, thickness, int(length)), pygame.Rect(self.CENTER_X - thickness // 2, int(self.CENTER_Y - self.INNER_B - length), thickness, int(length))]
        pygame.draw.rect(self.screen, bottom_color, (checkpoints[0].x - self.camera_x, checkpoints[0].y - self.camera_y, checkpoints[0].width, checkpoints[0].height))
        pygame.draw.rect(self.screen, top_color, (checkpoints[1].x - self.camera_x, checkpoints[1].y - self.camera_y, checkpoints[1].width, checkpoints[1].height))

    def _draw_map2_world(self, state):
        self.screen.blit(self.map2_img, (-self.camera_x, -self.camera_y))
        local_player = state.players.get(str(state.local_player_id), {})
        checkpoint_state = local_player.get("current_checkpoint", 0)
        finish_rect = pygame.Rect(946, 1684, 15, 183)
        checkpoint1_rect = pygame.Rect(1875, 200, 15, 200)
        checkpoint2_rect = pygame.Rect(780, 117, 15, 200)
        finish_color = self.PASSED_GREEN if checkpoint_state == 2 else self.WHITE
        checkpoint1_color = self.PASSED_GREEN if checkpoint_state >= 1 else self.BLUE
        checkpoint2_color = self.PASSED_GREEN if checkpoint_state >= 2 else self.BLUE
        pygame.draw.rect(self.screen, finish_color, (finish_rect.x - self.camera_x, finish_rect.y - self.camera_y, finish_rect.width, finish_rect.height))
        pygame.draw.rect(self.screen, checkpoint1_color, (checkpoint1_rect.x - self.camera_x, checkpoint1_rect.y - self.camera_y, checkpoint1_rect.width, checkpoint1_rect.height))
        pygame.draw.rect(self.screen, checkpoint2_color, (checkpoint2_rect.x - self.camera_x, checkpoint2_rect.y - self.camera_y, checkpoint2_rect.width, checkpoint2_rect.height))

    def _draw_map3_world(self, state):
        self.screen.blit(self.map3_img, (-self.camera_x, -self.camera_y))
        local_player = state.players.get(str(state.local_player_id), {})
        checkpoint_state = local_player.get("current_checkpoint", 0)
        finish_rect = pygame.Rect(1463, 94, 15, 206)
        checkpoint1_rect = pygame.Rect(800, 1705, 15, 203)
        checkpoint2_rect = pygame.Rect(720, 743, 15, 202)
        finish_color = self.PASSED_GREEN if checkpoint_state == 2 else self.WHITE
        checkpoint1_color = self.PASSED_GREEN if checkpoint_state >= 1 else self.BLUE
        checkpoint2_color = self.PASSED_GREEN if checkpoint_state >= 2 else self.BLUE
        pygame.draw.rect(self.screen, finish_color, (finish_rect.x - self.camera_x, finish_rect.y - self.camera_y, finish_rect.width, finish_rect.height))
        pygame.draw.rect(self.screen, checkpoint1_color, (checkpoint1_rect.x - self.camera_x, checkpoint1_rect.y - self.camera_y, checkpoint1_rect.width, checkpoint1_rect.height))
        pygame.draw.rect(self.screen, checkpoint2_color, (checkpoint2_rect.x - self.camera_x, checkpoint2_rect.y - self.camera_y, checkpoint2_rect.width, checkpoint2_rect.height))

    def _draw_world(self, state):
        if state.selected_map == "map1":
            self._draw_map1_world(state)
        elif state.selected_map == "map2":
            self._draw_map2_world(state)
        elif state.selected_map == "map3":
            self._draw_map3_world(state)
        else:
            self.screen.fill(self.GREEN)

    def _draw_players(self, state):
        for player in state.players.values():
            sprite = self.car_sprites.get(player.get("color_name", "red"), self.car_sprites["red"])
            rotated_car = pygame.transform.rotozoom(sprite, player["angle"] - 90, 1)
            rect = rotated_car.get_rect(center=(player["x"] - self.camera_x, player["y"] - self.camera_y))
            self.screen.blit(rotated_car, rect)
            label = player.get("username", f"P{player['player_id']}")
            if player["player_id"] == state.local_player_id:
                label += " (You)"
            text = self.small_font.render(label, True, self.BLACK)
            self.screen.blit(text, (rect.centerx - text.get_width() // 2, rect.y - 22))

    def _draw_minimap(self, state):
        if state.selected_map != "map1":
            return
        map_surface = pygame.Surface((self.MINIMAP_SIZE, self.MINIMAP_SIZE))
        map_surface.fill((40, 40, 40))
        pygame.draw.ellipse(map_surface, self.GRAY, ((self.CENTER_X - self.OUTER_A) * self.minimap_scale_x, (self.CENTER_Y - self.OUTER_B) * self.minimap_scale_y, self.OUTER_A * 2 * self.minimap_scale_x, self.OUTER_B * 2 * self.minimap_scale_y))
        pygame.draw.ellipse(map_surface, self.GREEN, ((self.CENTER_X - self.INNER_A) * self.minimap_scale_x, (self.CENTER_Y - self.INNER_B) * self.minimap_scale_y, self.INNER_A * 2 * self.minimap_scale_x, self.INNER_B * 2 * self.minimap_scale_y))
        for player in state.players.values():
            color = (220, 50, 50) if player["player_id"] == state.local_player_id else (50, 50, 220)
            pygame.draw.circle(map_surface, color, (int(player["x"] * self.minimap_scale_x), int(player["y"] * self.minimap_scale_y)), 4)
        self.screen.blit(map_surface, (self.WIDTH - self.MINIMAP_SIZE - 10, 10))

    def _draw_ui(self, state):
        snapshot = state.server_snapshot or {}
        local_player = state.players.get(str(state.local_player_id), {})
        laps = local_player.get("laps", 0)
        max_laps = snapshot.get("max_laps", 3)
        phase = snapshot.get("phase", "waiting")
        race_elapsed = snapshot.get("race_elapsed", 0.0)
        best_lap_time = local_player.get("best_lap_time")
        finish_time = local_player.get("finish_time")
        lap_start_time = local_player.get("lap_start_time", 0.0)
        current_lap_time = finish_time - lap_start_time if finish_time is not None else (race_elapsed - lap_start_time if phase == "racing" else 0.0)
        self.screen.blit(self.font.render(f"Laps: {laps}/{max_laps}", True, self.BLACK), (20, 20))
        self.screen.blit(self.font.render(f"Current Lap: {self._format_time(current_lap_time)}", True, self.BLACK), (20, 60))
        self.screen.blit(self.font.render(f"Best Lap: {self._format_time(best_lap_time)}", True, self.BLACK), (20, 100))
        if phase == "countdown":
            countdown = max(0, math.ceil(snapshot.get("countdown_remaining", 0)))
            msg = "GO!" if countdown == 0 else str(countdown)
            render = self.big_font.render(msg, True, self.WHITE)
            self.screen.blit(render, (self.WIDTH // 2 - render.get_width() // 2, self.HEIGHT // 2 - 80))
        elif phase == "finished":
            render = self.big_font.render("FINISHED!", True, self.WHITE)
            self.screen.blit(render, (self.WIDTH // 2 - render.get_width() // 2, self.HEIGHT // 2 - 80))
        leaderboard_y = 150
        self.screen.blit(self.small_font.render("Lobby Times", True, self.BLACK), (20, leaderboard_y))
        leaderboard_y += 24
        ranked_players = sorted(state.players.values(), key=lambda p: (p.get("finish_time") if p.get("finish_time") is not None else 999999, -p.get("laps", 0)))
        for player in ranked_players[:8]:
            player_total = player.get("finish_time")
            if player_total is None:
                player_total = race_elapsed
            line = f"{player.get('username', 'Player')} - {self._format_time(player_total)}"
            self.screen.blit(self.small_font.render(line, True, self.BLACK), (20, leaderboard_y))
            leaderboard_y += 22

    def draw(self, state):
        self._draw_world(state)
        self._draw_players(state)
        self._draw_ui(state)
        self._draw_minimap(state)
