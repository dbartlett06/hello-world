from operator import index
import os
import pygame
import sys
import time
from UI import Button, InputField, PixelButton, get_font

BG_COLOR = (15, 15, 15)
TITLE_COLOR = (0, 0, 0)
ERROR_COLOR = (255, 80, 80)
MENU_GREEN = (0, 150, 0)
MENU_GRAY = (180, 180, 180)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BLUE = (50, 50, 220)

BASE_DIR = os.path.dirname(__file__)
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

COLORS = [
    ("red", (200, 50, 50)),
    ("blue", (50, 80, 220)),
    ("yellow", (230, 210, 40)),
    ("green", (50, 170, 70)),
    ("orange", (230, 140, 40)),
]


def asset_path(filename):
    return os.path.join(ASSETS_DIR, filename)


def format_time(value):
    if value is None:
        return "--"
    try:
        total_seconds = float(value)
        minutes = int(total_seconds // 60)
        seconds = total_seconds % 60
        return f"{minutes}:{seconds:05.2f}"
    except Exception:
        return str(value)


def draw_back_button(screen, rect, fill_color):
    mouse_pos = pygame.mouse.get_pos()
    hovered = rect.collidepoint(mouse_pos)
    border_color = WHITE if not hovered else (180, 180, 180)

    pygame.draw.ellipse(screen, fill_color, rect)
    pygame.draw.ellipse(screen, border_color, rect, 2)

    cx = rect.centerx
    cy = rect.centery
    pygame.draw.line(screen, border_color, (cx + 5, cy - 7), (cx - 4, cy), 2)
    pygame.draw.line(screen, border_color, (cx - 4, cy), (cx + 5, cy + 7), 2)


class LoginScreen:
    def __init__(self, screen):
        self.screen = screen
        self.label_font = get_font()
        self.error_message = ""

        w, h = self.screen.get_size()
        cx, cy = w // 2, h // 2

        self.username_field = InputField(cx - 150, cy, 300, "Username")
        self.password_field = InputField(cx - 150, cy + 70, 300, "Password", password=True)

        self.login_button = Button(cx - 160, cy + 140, 140, 40, "Log In")
        self.signup_button = Button(cx + 20, cy + 140, 140, 40, "Sign Up")

        self.title_font = pygame.font.Font(None, 72)

    def attempt_login(self, state):
        username = self.username_field.text.strip()
        password_text = self.password_field.text.strip()

        if not username or not password_text:
            self.error_message = "Please enter both username and password."
            return

        if not state.network:
            self.error_message = "Not connected to server."
            return

        try:
            response = state.network.login(username, password_text)
            if response.get("success"):
                state.username = username
                state.logged_in = True
                self.error_message = ""
                state.current_screen = "main_menu"
            else:
                self.error_message = response.get("message", "Invalid login")
        except Exception as e:
            self.error_message = str(e)

    def handle_event(self, event, state):
        self.username_field.handle_event(event)
        self.password_field.handle_event(event)

        if self.login_button.is_clicked(event):
            self.attempt_login(state)

        if self.signup_button.is_clicked(event):
            self.error_message = ""
            state.current_screen = "signup"

    def update(self, state):
        pass

    def draw(self, state):
        self.screen.fill(BG_COLOR)

        w, h = self.screen.get_size()
        cx = w // 2

        title = self.title_font.render("PYRACE", True, WHITE)
        self.screen.blit(title, title.get_rect(center=(cx, h // 2 - 140)))

        self.username_field.draw(self.screen)
        self.password_field.draw(self.screen)
        self.login_button.draw(self.screen, get_font())
        self.signup_button.draw(self.screen, get_font())

        if self.error_message:
            img = self.label_font.render(self.error_message, True, ERROR_COLOR)
            self.screen.blit(img, img.get_rect(center=(cx, self.login_button.rect.y - 30)))


class SignUpScreen:
    def __init__(self, screen):
        self.screen = screen
        self.label_font = get_font()
        self.error_message = ""

        w, h = self.screen.get_size()
        cx = w // 2

        self.username_field = InputField(cx - 150, 260, 300, "Username")
        self.password_field = InputField(cx - 150, 330, 300, "Password", password=True)
        self.retype_field = InputField(cx - 150, 400, 300, "Retype Password", password=True)

        self.signup_button = Button(cx - 100, 480, 200, 40, "Create Account")
        self.back_button_rect = pygame.Rect(10, 10, 34, 34)

        self.title_font = pygame.font.Font(None, 60)

    def attempt_signup(self, state):
        username = self.username_field.text.strip()
        password = self.password_field.text.strip()
        retype = self.retype_field.text.strip()

        if not username or not password or not retype:
            self.error_message = "Please fill in all fields."
            return

        if password != retype:
            self.error_message = "Passwords do not match"
            return

        if not state.network:
            self.error_message = "Not connected to server."
            return

        try:
            response = state.network.signup(username, password)
            if response.get("success"):
                state.username = username
                state.logged_in = True
                self.error_message = ""
                state.current_screen = "main_menu"
            else:
                self.error_message = response.get("message", "Signup failed")
        except Exception as e:
            self.error_message = str(e)

    def handle_event(self, event, state):
        self.username_field.handle_event(event)
        self.password_field.handle_event(event)
        self.retype_field.handle_event(event)

        if event.type == pygame.MOUSEBUTTONDOWN and self.back_button_rect.collidepoint(event.pos):
            state.current_screen = "login"

        if self.signup_button.is_clicked(event):
            self.attempt_signup(state)

    def update(self, state):
        pass

    def draw(self, state):
        self.screen.fill(BG_COLOR)

        w = self.screen.get_width()
        cx = w // 2

        title = self.title_font.render("CREATE ACCOUNT", True, WHITE)
        self.screen.blit(title, title.get_rect(center=(cx, 150)))

        draw_back_button(self.screen, self.back_button_rect, BG_COLOR)
        self.username_field.draw(self.screen)
        self.password_field.draw(self.screen)
        self.retype_field.draw(self.screen)
        self.signup_button.draw(self.screen, get_font())

        if self.error_message:
            img = self.label_font.render(self.error_message, True, ERROR_COLOR)
            self.screen.blit(img, img.get_rect(center=(cx, self.signup_button.rect.y - 30)))


class MainMenuScreen:
    def __init__(self, screen):
        self.screen = screen

        w, h = self.screen.get_size()
        cx = w // 2

        self.panel_width = 700
        self.panel_x = cx - self.panel_width // 2

        self.title_font = pygame.font.Font(None, 60)

        self.start_button = PixelButton(cx - 100, h // 2, 200, 50, "START")
        self.leaderboard_button = PixelButton(cx - 100, h // 2 + 80, 200, 50, "LEADERBOARD")

    def handle_event(self, event, state):
        if self.start_button.is_clicked(event):
            state.current_screen = "lobby_entry"

        if self.leaderboard_button.is_clicked(event):
            state.current_screen = "leaderboard"

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            pygame.quit()
            sys.exit()

    def update(self, state):
        pass

    def draw(self, state):
        w, h = self.screen.get_size()
        cx = w // 2

        self.screen.fill(MENU_GREEN)
        pygame.draw.rect(self.screen, MENU_GRAY, (self.panel_x, 0, self.panel_width, h))

        title = self.title_font.render("PYRACE", True, TITLE_COLOR)
        self.screen.blit(title, title.get_rect(center=(cx, 200)))

        self.start_button.draw(self.screen)
        self.leaderboard_button.draw(self.screen)


class LeaderboardScreen:
    def __init__(self, screen):
        self.screen = screen
        self.title_font = pygame.font.Font(None, 52)
        self.header_font = pygame.font.Font(None, 30)
        self.row_font = pygame.font.Font(None, 28)
        self.small_font = pygame.font.Font(None, 24)
        self.back_button_rect = pygame.Rect(10, 10, 34, 34)
        self.error_message = ""
        self.selected_map = "map1"
        self.rows = []

    def get_filter_buttons(self):
        w = self.screen.get_width()
        cx = w // 2

        button_width = 110
        button_height = 36
        gap = 20
        y = 188

        total_width = (button_width * 3) + (gap * 2)
        start_x = cx - total_width // 2

        return {
            "map1": pygame.Rect(start_x, y, button_width, button_height),
            "map2": pygame.Rect(start_x + (button_width + gap), y, button_width, button_height),
            "map3": pygame.Rect(start_x + 2 * (button_width + gap), y, button_width, button_height),
        }

    def handle_event(self, event, state):
        filter_buttons = self.get_filter_buttons()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.back_button_rect.collidepoint(event.pos):
                state.current_screen = "main_menu"
                return

            for map_name, rect in filter_buttons.items():
                if rect.collidepoint(event.pos):
                    self.selected_map = map_name
                    self.rows = []
                    return

    def update(self, state):
        if self.rows:
            return

        if not state.network:
            self.error_message = "Not connected to server."
            return

        try:
            response = state.network.get_leaderboard(self.selected_map, 10)
            self.rows = response.get("rows", [])
            self.error_message = ""
        except Exception as e:
            self.rows = []
            self.error_message = str(e)

    def _draw_filter_button(self, rect, label, active):
        fill = (210, 210, 210) if active else (190, 190, 190)
        pygame.draw.rect(self.screen, fill, rect, border_radius=8)
        pygame.draw.rect(self.screen, BLACK, rect, 2, border_radius=8)
        text = self.small_font.render(label, True, BLACK)
        self.screen.blit(text, text.get_rect(center=rect.center))

    def draw(self, state):
        w, h = self.screen.get_size()
        cx = w // 2
        filter_buttons = self.get_filter_buttons()

        self.screen.fill(MENU_GREEN)

        panel_width = 850
        panel_x = (w - panel_width) // 2
        pygame.draw.rect(self.screen, MENU_GRAY, (panel_x, 0, panel_width, h))

        title = self.title_font.render("LEADERBOARD", True, TITLE_COLOR)
        self.screen.blit(title, title.get_rect(center=(cx, 140)))

        subtitle_text = f"Top 10 Best Times - {self.selected_map.upper()}"
        subtitle = self.small_font.render(subtitle_text, True, TITLE_COLOR)
        self.screen.blit(subtitle, subtitle.get_rect(center=(cx, 175)))

        draw_back_button(self.screen, self.back_button_rect, MENU_GREEN)

        self._draw_filter_button(filter_buttons["map1"], "Map 1", self.selected_map == "map1")
        self._draw_filter_button(filter_buttons["map2"], "Map 2", self.selected_map == "map2")
        self._draw_filter_button(filter_buttons["map3"], "Map 3", self.selected_map == "map3")

        box_width = 700
        box_height = 470
        box_x = cx - box_width // 2
        box_y = 240

        pygame.draw.rect(self.screen, (200, 200, 200), (box_x, box_y, box_width, box_height), border_radius=12)
        pygame.draw.rect(
            self.screen,
            (185, 185, 185),
            (box_x, box_y, box_width, 50),
            border_top_left_radius=12,
            border_top_right_radius=12
        )

        rank_x = box_x + 40
        user_x = box_x + 140
        time_x = box_x + 540

        self.screen.blit(self.header_font.render("Rank", True, BLACK), (rank_x, box_y + 12))
        self.screen.blit(self.header_font.render("Username", True, BLACK), (user_x, box_y + 12))
        self.screen.blit(self.header_font.render("Best Time", True, BLACK), (time_x, box_y + 12))

        if self.error_message:
            img = self.row_font.render(self.error_message, True, ERROR_COLOR)
            self.screen.blit(img, img.get_rect(center=(cx, box_y + 100)))
            return

        if not self.rows:
            img = self.row_font.render("No scores yet.", True, BLACK)
            self.screen.blit(img, img.get_rect(center=(cx, box_y + 100)))
            return

        row_height = 38
        start_y = box_y + 60

        for index, row in enumerate(self.rows[:10], start=1):
            y = start_y + (index - 1) * row_height
            row_color = (235, 235, 235) if index % 2 == 1 else (220, 220, 220)
            pygame.draw.rect(
                self.screen,
                row_color,
                (box_x + 12, y - 4, box_width - 24, row_height - 2),
                border_radius=6
            )

            username = str(row.get("username", "Unknown"))
            best_time_value = row.get("best_time", 0.0)

            try:
                best_time = format_time(float(best_time_value))
            except (TypeError, ValueError):
                best_time = "N/A"

            self.screen.blit(self.row_font.render(str(index), True, BLACK), (rank_x, y))
            self.screen.blit(self.row_font.render(username, True, BLACK), (user_x, y))
            self.screen.blit(self.row_font.render(best_time, True, BLACK), (time_x, y))


class LobbyEntryScreen:
    def __init__(self, screen):
        self.screen = screen
        self.title_font = pygame.font.Font(None, 56)
        self.label_font = get_font()

        w, h = self.screen.get_size()
        cx = w // 2

        self.back_button_rect = pygame.Rect(10, 10, 34, 34)
        self.code_field = InputField(cx - 150, 360, 300, "Lobby Code")
        self.create_button = PixelButton(cx - 220, 440, 180, 50, "CREATE LOBBY")
        self.join_button = PixelButton(cx + 40, 440, 180, 50, "JOIN LOBBY")
        self.error_message = ""

    def _enter_lobby(self, state, lobby_state):
        state.in_lobby = lobby_state.get("in_lobby", False)
        state.lobby_state = lobby_state
        state.lobby_code = lobby_state.get("lobby_code", "")
        state.current_screen = "lobby_room"

    def handle_event(self, event, state):
        self.code_field.handle_event(event)

        if event.type == pygame.MOUSEBUTTONDOWN and self.back_button_rect.collidepoint(event.pos):
            state.current_screen = "main_menu"
            return

        if self.create_button.is_clicked(event):
            try:
                lobby_state = state.network.create_lobby(state.username, state.selected_color)
                self.error_message = ""
                self._enter_lobby(state, lobby_state)
            except Exception as e:
                self.error_message = str(e)

        if self.join_button.is_clicked(event):
            try:
                lobby_state = state.network.join_lobby(self.code_field.text, state.username, state.selected_color)
                self.error_message = ""
                self._enter_lobby(state, lobby_state)
            except Exception as e:
                self.error_message = str(e)

    def update(self, state):
        pass

    def draw(self, state):
        self.screen.fill(MENU_GREEN)

        w, h = self.screen.get_size()
        cx = w // 2

        pygame.draw.rect(self.screen, MENU_GRAY, (cx - 360, 110, 720, 460), border_radius=20)

        title = self.title_font.render("MULTIPLAYER LOBBY", True, BLACK)
        self.screen.blit(title, title.get_rect(center=(cx, 180)))

        subtitle = self.label_font.render("Create a lobby or enter a code to join one.", True, BLACK)
        self.screen.blit(subtitle, subtitle.get_rect(center=(cx, 230)))

        draw_back_button(self.screen, self.back_button_rect, MENU_GREEN)
        self.code_field.draw(self.screen)
        self.create_button.draw(self.screen)
        self.join_button.draw(self.screen)

        if self.error_message:
            img = self.label_font.render(self.error_message, True, ERROR_COLOR)
            self.screen.blit(img, img.get_rect(center=(cx, 520)))


class LobbyRoomScreen:
    def __init__(self, screen):
        self.screen = screen
        self.title_font = pygame.font.Font(None, 52)
        self.header_font = pygame.font.Font(None, 34)
        self.text_font = pygame.font.Font(None, 28)
        self.small_font = pygame.font.Font(None, 24)
        self.back_button_rect = pygame.Rect(10, 10, 34, 34)
        self.start_button = PixelButton(self.screen.get_width() - 260, 95, 200, 50, "PLAY")
        self.leave_button = PixelButton(self.screen.get_width() - 260, 155, 200, 50, "LEAVE LOBBY")
        self.error_message = ""
        self.last_poll = 0.0

        self.map2_preview = pygame.transform.scale(
            pygame.image.load(asset_path("Track.png")).convert(), (360, 220)
        )
        self.map3_preview = pygame.transform.scale(
            pygame.image.load(asset_path("Track_2.png")).convert(), (360, 220)
        )
        self.map1_preview = self._create_map1_preview(360, 220)

    def _create_map1_preview(self, width, height):
        surface = pygame.Surface((width, height))
        surface.fill(MENU_GREEN)

        outer_rect = pygame.Rect(0, 0, int(width * 0.82), int(height * 0.72))
        outer_rect.center = (width // 2, height // 2)

        inner_rect = pygame.Rect(0, 0, int(width * 0.56), int(height * 0.42))
        inner_rect.center = (width // 2, height // 2)

        pygame.draw.ellipse(surface, MENU_GRAY, outer_rect)
        pygame.draw.ellipse(surface, MENU_GREEN, inner_rect)

        start_width = max(6, int(width * 0.025))
        start_height = max(24, int(height * 0.16))
        start_x = width // 2 - start_width // 2
        start_y = outer_rect.bottom - start_height - 4
        pygame.draw.rect(surface, WHITE, (start_x, start_y, start_width, start_height))

        checkpoint_height = max(22, int(height * 0.14))
        checkpoint_y = outer_rect.top + 4
        pygame.draw.rect(surface, BLUE, (start_x, checkpoint_y, start_width, checkpoint_height))

        return surface

    def _get_selected_preview(self, map_name):
        if map_name == "map2":
            return self.map2_preview
        if map_name == "map3":
            return self.map3_preview
        return self.map1_preview

    def _color_boxes(self):
        boxes = []
        start_x = 70
        y = 585
        for i, (name, color) in enumerate(COLORS):
            rect = pygame.Rect(start_x + i * 110, y, 90, 55)
            boxes.append((name, color, rect))
        return boxes

    def _map_buttons(self):
        return {
            "map1": pygame.Rect(70, 110, 120, 38),
            "map2": pygame.Rect(200, 110, 120, 38),
            "map3": pygame.Rect(330, 110, 120, 38),
        }

    def _apply_lobby_state(self, state, lobby_state):
        state.lobby_state = lobby_state
        state.in_lobby = lobby_state.get("in_lobby", False)
        state.lobby_code = lobby_state.get("lobby_code", "")
        state.selected_map = lobby_state.get("selected_map", state.selected_map)

        for player in lobby_state.get("players", []):
            if player.get("player_id") == state.local_player_id:
                state.selected_color = player.get("color_name", state.selected_color)

        if lobby_state.get("race_started") and lobby_state.get("player_in_race"):
            race_snapshot = lobby_state.get("race_snapshot") or {}
            state.server_snapshot = race_snapshot
            state.players = race_snapshot.get("players", {})
            state.selected_map = race_snapshot.get("selected_map", state.selected_map)
            state.joined_race = True
            state.current_screen = "game"

    def handle_event(self, event, state):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.back_button_rect.collidepoint(event.pos):
                try:
                    state.network.leave_lobby()
                except Exception:
                    pass
                state.in_lobby = False
                state.lobby_code = ""
                state.lobby_state = None
                state.current_screen = "main_menu"
                return

            for color_name, _, rect in self._color_boxes():
                if rect.collidepoint(event.pos):
                    try:
                        lobby_state = state.network.set_lobby_options(color_name=color_name)
                        self.error_message = ""
                        self._apply_lobby_state(state, lobby_state)
                    except Exception as e:
                        self.error_message = str(e)
                    return

            map_buttons = self._map_buttons()
            is_host = bool((state.lobby_state or {}).get("is_host"))
            if is_host:
                for map_name, rect in map_buttons.items():
                    if rect.collidepoint(event.pos):
                        try:
                            lobby_state = state.network.set_lobby_options(selected_map=map_name)
                            self.error_message = ""
                            self._apply_lobby_state(state, lobby_state)
                        except Exception as e:
                            self.error_message = str(e)
                        return

        if self.start_button.is_clicked(event):
            try:
                lobby_state = state.network.start_lobby_race()
                self.error_message = ""
                self._apply_lobby_state(state, lobby_state)
            except Exception as e:
                self.error_message = str(e)

        if self.leave_button.is_clicked(event):
            try:
                state.network.leave_lobby()
            except Exception:
                pass
            state.in_lobby = False
            state.lobby_code = ""
            state.lobby_state = None
            state.current_screen = "main_menu"

    def update(self, state):
        if not state.network or not state.in_lobby:
            return

        now = time.time()
        if now - self.last_poll < 0.5:
            return

        self.last_poll = now
        try:
            lobby_state = state.network.get_lobby_state()
            self._apply_lobby_state(state, lobby_state)
            self.error_message = ""
        except Exception as e:
            self.error_message = str(e)

    def draw(self, state):
        lobby = state.lobby_state or {}

        self.screen.fill(MENU_GREEN)
        w, h = self.screen.get_size()

        pygame.draw.rect(self.screen, MENU_GRAY, (40, 70, w - 80, h - 140), border_radius=24)
        draw_back_button(self.screen, self.back_button_rect, MENU_GREEN)

        title = self.title_font.render("LOBBY", True, BLACK)
        self.screen.blit(title, title.get_rect(center=(w // 2, 95)))

        code_text = self.header_font.render(f"Code: {lobby.get('lobby_code', '----')}", True, BLACK)
        self.screen.blit(code_text, (70, 80))

        host_text = self.text_font.render("Host can choose the map and start the race.", True, BLACK)
        self.screen.blit(host_text, (70, 150))

        map_buttons = self._map_buttons()
        is_host = bool(lobby.get("is_host"))
        selected_map = lobby.get("selected_map", state.selected_map)

        for map_name, rect in map_buttons.items():
            fill = (210, 210, 210) if selected_map == map_name else (190, 190, 190)
            pygame.draw.rect(self.screen, fill, rect, border_radius=8)
            pygame.draw.rect(self.screen, BLACK, rect, 2, border_radius=8)
            label = self.small_font.render(map_name.upper(), True, BLACK)
            self.screen.blit(label, label.get_rect(center=rect.center))

        if not is_host:
            note = self.small_font.render("Only the host can change the map.", True, BLACK)
            self.screen.blit(note, (470, 118))

        player_panel = pygame.Rect(70, 200, 520, 350)
        pygame.draw.rect(self.screen, (205, 205, 205), player_panel, border_radius=16)
        pygame.draw.rect(
            self.screen,
            (185, 185, 185),
            (player_panel.x, player_panel.y, player_panel.width, 42),
            border_top_left_radius=16,
            border_top_right_radius=16,
        )
        self.screen.blit(self.header_font.render("Players", True, BLACK), (player_panel.x + 16, player_panel.y + 8))

        preview_panel = pygame.Rect(630, 220, w - 700, 330)
        pygame.draw.rect(self.screen, (205, 205, 205), preview_panel, border_radius=16)
        pygame.draw.rect(
            self.screen,
            (185, 185, 185),
            (preview_panel.x, preview_panel.y, preview_panel.width, 42),
            border_top_left_radius=16,
            border_top_right_radius=16,
        )
        self.screen.blit(self.header_font.render("Map Preview", True, BLACK), (preview_panel.x + 16, preview_panel.y + 8))

        preview = self._get_selected_preview(selected_map)
        preview_rect = preview.get_rect(center=(preview_panel.centerx, preview_panel.y + 155))
        self.screen.blit(preview, preview_rect)

        selected_map_text = self.header_font.render(selected_map.upper(), True, BLACK)
        self.screen.blit(selected_map_text, selected_map_text.get_rect(center=(preview_panel.centerx, preview_panel.bottom - 48)))

        preview_note = self.small_font.render("Current map selected by the host", True, BLACK)
        self.screen.blit(preview_note, preview_note.get_rect(center=(preview_panel.centerx, preview_panel.bottom - 22)))

        players = lobby.get("players", [])
        for i, player in enumerate(players):
            y = player_panel.y + 55 + i * 48
            row = pygame.Rect(player_panel.x + 12, y - 4, player_panel.width - 24, 38)
            pygame.draw.rect(
                self.screen,
                (235, 235, 235) if i % 2 == 0 else (220, 220, 220),
                row,
                border_radius=8,
            )
            tag = " (Host)" if player.get("player_id") == lobby.get("host_id") else ""
            if player.get("player_id") == state.local_player_id:
                tag += " (You)"
            color_text = player.get("color_name", "red").upper()
            name = f"{player.get('username', 'Player')}{tag}"
            self.screen.blit(self.text_font.render(name, True, BLACK), (row.x + 12, row.y + 7))
            self.screen.blit(self.text_font.render(color_text, True, BLACK), (row.right - 120, row.y + 7))

        color_title = self.header_font.render("Your Car Color", True, BLACK)
        self.screen.blit(color_title, (70, 555))

        for color_name, color_value, rect in self._color_boxes():
            selected = state.selected_color == color_name
            pygame.draw.rect(self.screen, color_value, rect, border_radius=10)
            pygame.draw.rect(self.screen, WHITE if selected else BLACK, rect, 4 if selected else 2, border_radius=10)
            label = self.small_font.render(color_name.upper(), True, BLACK)
            self.screen.blit(label, label.get_rect(center=rect.center))

        self.leave_button.draw(self.screen)
        if is_host:
            self.start_button.draw(self.screen)
        else:
            wait_text = self.text_font.render("Waiting for host to press PLAY", True, BLACK)
            self.screen.blit(wait_text, (w - 330, 110))

        if self.error_message:
            err = self.small_font.render(self.error_message, True, ERROR_COLOR)
            self.screen.blit(err, (70, h - 55))