from abc import ABC, abstractmethod
class TreeNode(ABC):

    def __init__(self, value) -> None:
        self.value = value

    @abstractmethod
    def sum(self):
        pass

    @abstractmethod
    def all_leaves_even(self):
        pass