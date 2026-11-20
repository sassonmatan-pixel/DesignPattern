from abc import ABC, abstractmethod


class State(ABC):
    """ממשק בסיס לכל מצבי החללית."""

    name = "state"

    def is_over(self):
        return False

    @abstractmethod
    def play_turn(self, ship):
        """מה קורה בתור אחד כשהחללית נמצאת במצב הזה."""
        pass
