class FuelTank:
    """מערכת פנימית: כמות הדלק."""

    CAPACITY = 40

    def __init__(self):
        self.liters = self.CAPACITY   # מיכל מלא

    def consume(self, amount):
        self.liters = max(self.liters - amount, 0)

    def is_empty(self):
        return self.liters == 0

    def get_level(self):
        return self.liters
