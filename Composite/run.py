from branch import Branch
from leaf import Leaf

root = Branch(23)
leaf3 = Leaf(6)
branch5 = Branch(5)
leaf2 = Leaf(2)
leaf4 = Leaf(4)

branch5.add_child(leaf2)
branch5.add_child(leaf4)
root.add_child(leaf3)
root.add_child(branch5)

print(root.sum())
print(root.all_leaves_even())