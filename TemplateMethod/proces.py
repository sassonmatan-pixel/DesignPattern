"""
להחליף בגדים
שתיית מים
ביצוע תרגיל כושר - משתנה
ומקלחת
"""
from abc import ABC, abstractmethod
class Proces(ABC):

    def proces(self):
        print(self.change_clothes())
        print(self.drinking_water())
        print(self.training())
        print(self.shower())

    @staticmethod
    def change_clothes():
        return str("תחליף בגדים")

    @staticmethod
    def drinking_water():
        return str("תשתה מים")

    @staticmethod
    def shower():
        return str("תתקלח")

    @staticmethod
    @abstractmethod
    def training():
        pass