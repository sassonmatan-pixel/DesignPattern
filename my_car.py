from abc import ABC, abstractmethod

class Mycar(ABC):

    @abstractmethod
    def finish_drive(self):
        pass

    @abstractmethod
    def fuel_status(self):
        pass

    @abstractmethod
    def increase_speed(self):
        pass

    @abstractmethod
    def location(self):
        pass

    @abstractmethod
    def slow_down(self):
        pass

    @abstractmethod
    def start_drive(self):
        pass

    @abstractmethod
    def turn_left(self):
        pass

    @abstractmethod
    def turn_right(self):
        pass
