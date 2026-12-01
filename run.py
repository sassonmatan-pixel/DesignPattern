from car_facade import CarFacade
from car_proxy import CarProxy

print("===== Driver (full access through the Facade) =====")
car = CarFacade()
car.increase_speed()      # נכשל - עוד לא התחלנו נסיעה
car.start_drive()
car.increase_speed()
car.increase_speed()
car.turn_right()
car.increase_speed()
car.finish_drive()        # נכשל - אי אפשר לכבות בזמן נסיעה
car.fuel_status()
car.location()

print("\n===== Parents (view-only through the Proxy) =====")
viewer = CarProxy(car)    # אותה מכונית בדיוק
viewer.fuel_status()
viewer.location()

for action in (viewer.increase_speed, viewer.turn_left, viewer.finish_drive):
    try:
        action()
    except PermissionError as e:
        print(f"{action.__name__}: {e}")

print("\n===== Driver finishes the drive =====")
car.slow_down()
car.slow_down()
car.slow_down()
car.finish_drive()
viewer.location()         # ההורים רואים את המיקום הסופי
