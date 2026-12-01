import random
from abc import ABC, abstractmethod

class State(ABC):

    name = "State"

    def is_over(self):
        return False

    def dodge(self, asteroids):
        lane = int(input("Choose lane 1-3: "))
        rocks = random.sample([1, 2, 3], asteroids)
        print("Asteroids in:", rocks)
        return lane not in rocks

    @abstractmethod
    def play_turn(self, ship):
        pass