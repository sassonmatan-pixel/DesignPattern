from State import State


class NewGame(State):
    name = "New game"

    def play_turn(self, ship):
        from spacecraft_in_good_working import GoodWorking

        print("Game started! Life points:", ship.life_point)
        ship.set_state(GoodWorking())