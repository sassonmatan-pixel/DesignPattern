from new_game import NewGame

class Spacecraft:

    MAX_LEVEL = 3
    def __init__(self):
        self.state = NewGame()
        self.life_point = 50
        self.level = 1

    def set_state(self, new_state):
        print(self.state.name)
        print(new_state.name)
        self.state = new_state

    def is_over(self):
        return self.state.is_over()

    def play_turn(self):
        self.state.play_turn(self)

