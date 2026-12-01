class GPS:
    """מערכת פנימית: מיקום על מפה (x, y)."""

    # איך כל כיוון משנה את הנקודה
    MOVES = {"North": (0, 1), "East": (1, 0), "South": (0, -1), "West": (-1, 0)}

    def __init__(self):
        self.x = 0
        self.y = 0

    def move(self, direction, distance):
        # ה-GPS לא מכיר את ההגה ואת המנוע - ה-Facade מעביר לו כיוון ומרחק
        dx, dy = self.MOVES[direction]
        self.x += dx * distance
        self.y += dy * distance

    def get_location(self):
        return self.x, self.y
