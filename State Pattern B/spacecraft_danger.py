from state import State
from finish_game_win import GameOverWin
from finish_game_lose import GameOverLose


class Distress(State):

    name = "Distress"
    def play_turn(self, ship):
        if self.dodge(2):
            print("Dodged!")
            ship.level += 1
            if ship.level > ship.MAX_LEVEL:
                ship.set_state(GameOverWin())
        else:
            print("Hit! -10")
            ship.life_point -= 10
            if ship.life_point <= 0:
                ship.set_state(GameOverLose())