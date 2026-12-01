from state import State
from spacecraft_danger import Distress
from finish_game_win import GameOverWin

class GoodWorking(State):

    name = "GoodWorking"
    def play_turn(self, ship):
        if self.dodge(1):
            print("Dodged!")
            ship.level += 1
            if ship.level > ship.MAX_LEVEL:
                ship.set_state(GameOverWin())
        else:
            print("Hit! -10")
            ship.life_point -= 10
            if ship.life_point < 30:
                ship.set_state(Distress())
