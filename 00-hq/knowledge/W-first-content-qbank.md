# W-first-content-qbank · Question bank author (Content): Ten original practice questions for one GATE CS topic

_Agent: Kavi · model gemma-4-26b-a4b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-28T02:53:16Z · status: waits for the free editor (closer.py)_

Original: UNVERIFIED
Syllabus: Data Structures (UNVERIFIED)

**Sources for key claims:**
1. Cormen, T. H., et al. *Introduction to Algorithms*. MIT Press.
2. GeeksforGeeks (Binary Search Tree section).
3. Official GATE CS Syllabus.

***

**Q1. A Binary Search Tree (BST) has the following preorder traversal: [10, 5, 15]. If the inorder traversal is [5, 10, 15], what is the root of the tree?**
A) 5
B) 10
C) 15
D) 0
**Correct Answer: B**
**Steps:**
1. In preorder, the first element is always the root.
2. The first element is 10.
3. Verify with inorder: 10 splits the list into [5] (left) and [15] (right).
4. This matches the preorder sequence.
**Syllabus: Data Structures (UNVERIFIED)**

**Q2. What is the maximum possible height (number of edges) of a Binary Search Tree containing $n = 5$ nodes?**
A) 2
B) 5
C) 4
D) $\lceil \log_2 5 \rceil$
**Correct Answer: C**
**Steps:**
1. Max height occurs in a skewed tree (a chain).
2. For $n$ nodes in a chain, the number of edges is $n - 1$.
3. $5 - 1 = 4$.
**Syllabus: Data Structures (UNVERIFIED)**

**Q3. What is the average-case time complexity for searching an element in a balanced Binary Search Tree?**
A) $O(1)$
B) $O(n)$
C) $O(\log n)$
D) $O(n \log n)$
**Correct Answer: C**
**Steps:**
1. In a balanced tree, each comparison eliminates half the remaining nodes.
2. This logarithmic reduction leads to $O(\log n)$.
**Syllabus: Data Structures (UNVERIFIED)**

**Q4. Can a Binary Search Tree be uniquely reconstructed using only its preorder traversal?**
A) Yes
B) No
C) Only if the tree is complete
D) Only if the tree is height-balanced
**Correct Answer: A**
**Steps:**
1. A BST's inorder traversal is always its elements in sorted order.
2. Preorder + Inorder uniquely defines any binary tree.
3. Since inorder is implicit in a BST, preorder alone is sufficient.
**Syllabus: Data Structures (UNVERIFIED)**

**Q5. A BST is constructed such that every node has only a right child (a right-skewed chain). If the tree has 7 nodes, what is its height?**
A) 5
B) 6
C) 7
D) 8
**Correct Answer: B**
**Steps:**
1. A right-skewed chain with $n$ nodes has $n-1$ edges.
2. $7 - 1 = 6$.
**Syllabus: Data Structures (UNVERIFIED)**

**Q6. When deleting a node with two children from a BST, which of the following is a valid replacement?**
A) The root of the tree
B) The node's immediate parent
C) The in-order successor
D) The node's left child
**Correct Answer: C**
**Steps:**
1. To maintain BST properties, replace the node with its in-order successor (smallest in right subtree) or in-order predecessor (largest in left subtree).
2. Option C is a standard valid method.
**Syllabus: Data Structures (UNVERIFIED)**

**Q7. Which traversal of a Binary Search Tree produces the elements in strictly ascending order?**
A) Preorder
B) Postorder
C) Inorder
D) Level-order
**Correct Answer: C**
**Steps:**
1. Inorder visits Left, Root, then Right.
2. In a BST, Left < Root < Right.
3. This sequence results in sorted order.
**Syllabus: Data Structures (UNVERIFIED)**

**Q8. What is the main advantage of an AVL tree over a standard Binary Search Tree?**
A) It uses less memory.
B) It guarantees $O(\log n)$ search time.
C) It is easier to implement.
D) It allows duplicate keys more easily.
**Correct Answer: B**
**Steps:**
1. Standard BSTs can become skewed ($O(n)$).
2. AVL trees use rotations to maintain balance.
3. This ensures the height remains logarithmic.
**Syllabus: Data Structures (UNVERIFIED)**

**Q9. What is the minimum number of leaf nodes in a non-empty Binary Search Tree with $n$ nodes?**
A) 0
B) 1
C) $n/2$
D) $n-1$
**Correct Answer: B**
**Steps:**
1. A skewed tree (all nodes have only one child) is a valid BST.
2. In a skewed tree, only the last node is a leaf.
3. Therefore, the minimum is 1.
**Syllabus: Data Structures (UNVERIFIED)**

**Q10. In a BST, the in-order successor of a node $X$ that has no right child is:**
A) The parent of $X$
B) The leftmost node in $X$'s left subtree
C) The lowest ancestor of $X$ such that $X$ is in that ancestor's left subtree
D) The root of the tree
**Correct Answer: C**
**Steps:**
1. If $X$ has no right child, the successor must be an ancestor.
2. We look for the first ancestor where we move "up and right".
3. This is the first ancestor that contains $X$ in its left subtree.
**Syllabus: Data Structures (UNVERIFIED)**
