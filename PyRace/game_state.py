class GameState:
    def __init__(self):
        self.current_screen = "login"
        self.username = ""
        self.password = ""

        self.network = None
        self.local_player_id = None
        self.players = {}
        self.selected_map = "map1"
        self.selected_color = "red"
        self.joined_race = False
        self.server_snapshot = None

        self.logged_in = False
        self.in_lobby = False
        self.lobby_code = ""
        self.lobby_state = None
        self.running = True
