class Steering:
    """מערכת פנימית: כיוון הנסיעה."""

    DIRECTIONS = ["North", "East", "South", "West"]   # לפי סיבוב עם כיוון השעון

    def __init__(self):
        self.index = 0           # מתחילים בצפון

    def turn_right(self):
        # % 4 מחזיר את האינדקס לתחילת הרשימה אחרי West
        self.index = (self.index + 1) % 4

    def turn_left(self):
        # בפייתון -1 % 4 == 3, אז משמאל ל-North מגיעים ל-West
        self.index = (self.index - 1) % 4

    def get_direction(self):
        return self.DIRECTIONS[self.index]
