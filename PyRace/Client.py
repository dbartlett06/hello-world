import sys
import pygame
import tkinter as tk
from tkinter import simpledialog, messagebox

from Network import Network
from game_state import GameState
from screens import (
    LoginScreen,
    SignUpScreen,
    MainMenuScreen,
    LeaderboardScreen,
    LobbyEntryScreen,
    LobbyRoomScreen,
)
from GameCode import GameScreen


def prompt_for_server_ip() -> str | None:
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    try:
        ip = simpledialog.askstring(
            "PyRace Server",
            "Enter server IP address:\n\nLeave blank for localhost.",
            initialvalue="127.0.0.1",
            parent=root,
        )
        if ip is None:
            return None

        ip = ip.strip()
        if not ip:
            ip = "127.0.0.1"
        return ip
    finally:
        root.destroy()


def show_connection_error(server_ip: str, error: Exception) -> None:
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        messagebox.showerror(
            "Connection Failed",
            f"Could not connect to server at {server_ip}:5555\n\n{error}",
            parent=root,
        )
    finally:
        root.destroy()


def main():
    server_ip = prompt_for_server_ip()
    if server_ip is None:
        return

    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.NOFRAME)
    pygame.display.set_caption("PyRace")
    clock = pygame.time.Clock()

    state = GameState()

    try:
        state.network = Network(server=server_ip)
        state.local_player_id = state.network.player_id
        print(f"Connected to server as player {state.local_player_id}")
    except Exception as e:
        show_connection_error(server_ip, e)
        pygame.quit()
        return

    screens = {
        "login": LoginScreen(screen),
        "signup": SignUpScreen(screen),
        "main_menu": MainMenuScreen(screen),
        "leaderboard": LeaderboardScreen(screen),
        "lobby_entry": LobbyEntryScreen(screen),
        "lobby_room": LobbyRoomScreen(screen),
        "game": GameScreen(screen),
    }

    running = True
    while running:
        clock.tick(60)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            screens[state.current_screen].handle_event(event, state)

        screens[state.current_screen].update(state)
        screens[state.current_screen].draw(state)
        pygame.display.flip()

    if state.network:
        state.network.close()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()