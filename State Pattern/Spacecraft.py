from new_game import NewGame


class Spacecraft:
    """ה-Context: מחזיק את הנתונים ואת המצב הנוכחי, ומעביר אליו את העבודה."""

    MAX_LEVEL = 3

    def __init__(self, life_point=50):
        self.life_point = life_point
        self.level = 1
        self.state = NewGame()

    def set_state(self, new_state):
        print(f"--> State: {self.state.name} -> {new_state.name}")
        self.state = new_state

    def play_turn(self):
        self.state.play_turn(self)

    def is_over(self):
        return self.state.is_over()
