from state import State

class GameOverWin(State):
    name = "GameOverWin"

    def play_turn(self, ship):
        print("You win!")

    def is_over(self):
        return True