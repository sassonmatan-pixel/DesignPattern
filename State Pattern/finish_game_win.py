from State import State


class WinGame(State):
    name = "Game over - win"

    def is_over(self):
        return True

    def play_turn(self, ship):
        print("You Win!")
