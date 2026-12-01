from tree_node import TreeNode
class Branch(TreeNode):
    def __init__(self, value):
        super().__init__(value)
        self.children = []

    def add_child(self,child):
        self.children.append(child)

    def sum(self):
        to_visit = [self]
        total = 0
        while len(to_visit) > 0:
            node = to_visit.pop(0)
            total += node.value
            if isinstance(node, Branch):
                to_visit.extend(node.children)
        return total

    def all_leaves_even(self):
        for child in self.children:
            if not child.all_leaves_even():
                return False
        return True

