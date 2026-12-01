from my_car import Mycar


class CarProxy(Mycar):
    """
    Proxy: עומד לפני מכונית קיימת ונותן גישה רק לצפייה.
    יורש מ-Mycar כדי להיראות כמו מכונית, ומחזיק את המכונית האמיתית בפנים.
    """

    def __init__(self, car):
        # מקבל מכונית קיימת מבחוץ - כדי לראות את המכונית שבאמת נוסעת
        self._car = car

    # ---------- מותר: מעביר הלאה למכונית האמיתית
    def fuel_status(self):
        return self._car.fuel_status()

    def location(self):
        return self._car.location()

    # ---------- אסור: חוסם
    def _denied(self):
        raise PermissionError("Access denied: this is a view-only connection")

    def start_drive(self):
        self._denied()

    def finish_drive(self):
        self._denied()

    def increase_speed(self):
        self._denied()

    def slow_down(self):
        self._denied()

    def turn_right(self):
        self._denied()

    def turn_left(self):
        self._denied()
