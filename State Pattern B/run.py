from spacecraft import Spacecraft
ship = Spacecraft()
while not ship.is_over():
    print(f"\nLife: {ship.life_point}  Level: {ship.level}")
    ship.play_turn()
ship.play_turn()

