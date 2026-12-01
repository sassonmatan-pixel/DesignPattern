from my_car import Mycar
from engine import Engine
from steering import Steering
from fuel_tank import FuelTank
from gps import GPS


class CarFacade(Mycar):
    """
    Facade: נותן למשתמש 8 פעולות פשוטות ומסתיר את 4 המערכות הפנימיות.
    כאן קורה כל החיבור בין המערכות - הן עצמן לא מכירות אחת את השנייה.
    """

    FUEL_PER_ACCELERATION = 2

    def __init__(self):
        # ה-Facade יוצר את המערכות ומחזיק אותן (has-a, לא ירושה)
        self._engine = Engine()
        self._steering = Steering()
        self._fuel = FuelTank()
        self._gps = GPS()

    # ---------- עזר פנימי
    def _drive_forward(self):
        """מזיז את המכונית לפי המהירות והכיוון - מחבר מנוע + הגה + GPS."""
        distance = self._engine.get_speed() // 10
        self._gps.move(self._steering.get_direction(), distance)

    # ---------- 8 הפעולות של הממשק
    def start_drive(self):
        # מנוע + דלק
        if self._fuel.is_empty():
            print("Can't start: the fuel tank is empty")
            return
        self._engine.start()
        print("Engine started. Ready to drive!")

    def finish_drive(self):
        if not self._engine.stop():
            print(f"Can't stop the engine at {self._engine.get_speed()} km/h - slow down to 0 first")
            return
        print("Drive finished. Engine off.")

    def increase_speed(self):
        # מנוע + דלק + GPS
        if self._fuel.is_empty():
            print("Out of fuel!")
            return
        if not self._engine.accelerate():
            print("Start the drive first")
            return
        self._fuel.consume(self.FUEL_PER_ACCELERATION)
        self._drive_forward()
        print(f"Speed: {self._engine.get_speed()} km/h")

    def slow_down(self):
        self._engine.brake()
        self._drive_forward()
        print(f"Speed: {self._engine.get_speed()} km/h")

    def turn_right(self):
        self._steering.turn_right()
        print(f"Turned right. Heading {self._steering.get_direction()}")

    def turn_left(self):
        self._steering.turn_left()
        print(f"Turned left. Heading {self._steering.get_direction()}")

    def fuel_status(self):
        level = self._fuel.get_level()
        print(f"Fuel: {level} / {FuelTank.CAPACITY} liters")
        return level

    def location(self):
        x, y = self._gps.get_location()
        print(f"Location: ({x}, {y}), heading {self._steering.get_direction()}")
        return x, y

    # ---------- תוספת לתצוגה הגרפית (קריאה בלבד, לא חלק מהממשק)
    def get_dashboard(self):
        """מחזיר את כל הנתונים שלוח המחוונים צריך, בלי לחשוף את המערכות עצמן."""
        x, y = self._gps.get_location()
        return {
            "speed": self._engine.get_speed(),
            "running": self._engine.is_running(),
            "direction": self._steering.get_direction(),
            "fuel": self._fuel.get_level(),
            "x": x,
            "y": y,
        }
