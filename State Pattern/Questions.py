import operator
import random

OPS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.floordiv,
}


def ask_question():
    """שואל תרגיל ומחזיר True אם התשובה נכונה."""
    sign = random.choice(list(OPS))
    a, b = random.randint(1, 9), random.randint(1, 9)
    if sign == "/":
        a = a * b  # כך החילוק תמיד יוצא מספר שלם

    result = OPS[sign](a, b)

    while True:
        try:
            user_answer = int(input(f"How much is {a} {sign} {b}? "))
            break
        except ValueError:
            print("Please enter a whole number")

    if user_answer == result:
        print("Correct!")
        return True
    print(f"Wrong! The answer was {result}")
    return False