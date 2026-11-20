from Spacecraft import Spacecraft

ship = Spacecraft(life_point=50)

while not ship.is_over():
    print(f"\n[Level {ship.level} | Life {ship.life_point} | {ship.state.name}]")
    ship.play_turn()

ship.play_turn()  # מצב הסיום מדפיס ניצחון / הפסד