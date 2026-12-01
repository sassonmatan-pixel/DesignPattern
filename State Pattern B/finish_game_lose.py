from state import State

class GameOverLose(State):
    name = "GameOverLose"

    def play_turn(self, ship):
        print("You lose!")

    def is_over(self):
        return True