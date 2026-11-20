from State import State
from Questions import ask_question

DISTRESS_LIMIT = 30  # מתחת לזה החללית במצוקה


class GoodWorking(State):
    name = "Good working"

    def play_turn(self, ship):
        from spacecraft_in_distress import Distress
        from finish_game_win import WinGame

        if ask_question():
            ship.level += 1
            if ship.level > ship.MAX_LEVEL:
                ship.set_state(WinGame())
        else:
            ship.life_point -= 10
            if ship.life_point < DISTRESS_LIMIT:
                ship.set_state(Distress())
