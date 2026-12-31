# W-first-content-qbank · Question bank author (Content): Ten original practice questions for one GATE CS topic

_Agent: Kavi · model gemma-4-26b-a4b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-28T06:22:47Z · status: waits for the free editor (closer.py)_

UNVERIFIED.
Originality and compliance with repo files pending.

Topic: Data Structures (Trees)

**Set 1**

1. Q: Binary tree with 15 nodes. Total null pointers?
   A: 16
   Steps: 1. Identify $n=15$. 2. Apply formula $n+1$. 3. Result 16.
   Syllabus: Binary Trees (UNVERIFIED)

2. Q: In-order traversal of a BST result?
   A: Sorted sequence
   Steps: 1. Visit left subtree. 2. Visit root. 3. Visit right subtree. 4. Resulting order: ascending.
   Syllabus: BST (UNVERIFIED)

3. Q: Maximum height of an AVL tree with $n$ nodes?
   A: $O(\log n)$
   Steps: 1. Note AVL balance property. 2. Height remains logarithmic. 3. Result $O(\log n)$.
   Syllabus: AVL Trees (UNVERIFIED)

4. Q: Location of minimum element in a Max-Heap?
   A: A leaf node
   Steps: 1. Parent $\ge$ children. 2. Min cannot have children. 3. Min resides at bottom level.
   Syllabus: Heap (UNVERIFIED)

5. Q: Search time complexity in a skewed BST?
   A: $O(n)$
   Steps: 1. Skewed tree behaves like a linked list. 2. Search requires linear traversal. 3. Complexity $O(n)$.
   Syllabus: BST (UNVERIFIED)

**Set 2**

6. Q: Left child index of node $i$ in a complete binary tree (1-based)?
   A: $2i$
   Steps: 1. Use array representation. 2. Apply left child formula $2i$.
   Syllabus: Binary Trees (UNVERIFIED)

7. Q: Tree where every node has 0 or 2 children?
   A: Full Binary Tree
   Steps: 1. Check node degrees. 2. Degree 0 or 2 only. 3. Definition matches Full Binary Tree.
   Syllabus: Binary Trees (UNVERIFIED)

8. Q: Time complexity to build a heap from $n$ elements?
   A: $O(n)$
   Steps: 1. Use bottom-up heapify. 2. Sum of heights equals linear time. 3. Result $O(n)$.
   Syllabus: Heap (UNVERIFIED)

9. Q: Allowed balance factors in an AVL tree?
   A: $\{-1, 0, 1\}$
   Steps: 1. Calculate height difference between subtrees. 2. Difference must stay $\le 1$. 3. Possible values: -1, 0, 1.
   Syllabus: AVL Trees (UNVERIFIED)

10. Q: Traversal order: Left, Right, Root?
    A: Post-order
    Steps: 1. Traverse left subtree. 2. Traverse right subtree. 3. Visit root last.
    Syllabus: Binary Trees (UNVERIFIED)

Ready for review.
