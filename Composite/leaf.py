from tree_node import TreeNode
class Leaf(TreeNode):
    def __init__(self, value):
        super().__init__(value)

    def sum(self):
        return self.value

    def all_leaves_even(self):
        return self.value % 2 == 0
