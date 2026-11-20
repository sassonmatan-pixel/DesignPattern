from State import State
from Questions import ask_question


class Distress(State):
    name = "Distress"

    def play_turn(self, ship):
        from finish_game_win import WinGame
        from finish_game_lose import GameOver

        print("!!! Warning: the spacecraft is in distress !!!")
        if ask_question():
            ship.level += 1
            if ship.level > ship.MAX_LEVEL:
                ship.set_state(WinGame())
        else:
            ship.life_point -= 10
            if ship.life_point <= 0:
                ship.life_point = 0
                ship.set_state(GameOver())
