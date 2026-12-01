from state import State
from spacecraft_survived import GoodWorking

class NewGame(State):
    name = "NewGame"

    def play_turn(self, ship):
        print("Game started")
        ship.set_state(GoodWorking())