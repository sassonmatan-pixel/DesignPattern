class Engine:
    """מערכת פנימית: התנעה ומהירות. לא יורשת מכלום ולא מכירה מערכות אחרות."""

    MAX_SPEED = 120
    STEP = 10

    def __init__(self):
        self.running = False     # מכונית חדשה יוצאת מהמפעל כבויה
        self.speed = 0           # ועומדת

    def start(self):
        self.running = True

    def stop(self):
        # מכבים רק כשהמכונית עומדת
        if self.speed > 0:
            return False
        self.running = False
        return True

    def accelerate(self):
        if not self.running:
            return False
        self.speed = min(self.speed + self.STEP, self.MAX_SPEED)
        return True

    def brake(self):
        self.speed = max(self.speed - self.STEP, 0)   # לא יורד מתחת ל-0

    def get_speed(self):
        return self.speed

    def is_running(self):
        return self.running
