from State import State


class GameOver(State):
    name = "Game over - lose"

    def is_over(self):
        return True

    def play_turn(self, ship):
        print("You lose!")
