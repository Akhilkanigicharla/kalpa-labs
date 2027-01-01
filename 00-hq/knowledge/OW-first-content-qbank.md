# OW-first-content-qbank · Question bank author (Content): Ten original practice questions for one GATE CS topic

_Agent: Kalpa · model gemini-3.6-flash · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2027-01-01T11:50:47Z · status: waits for the free editor (closer.py)_

**GATE CS 2027 Practice Set: Data Structures & Algorithms (Binary Heaps & Priority Queues)**

**Syllabus Line Tested:** Section 3 (Programming and Data Structures) & Section 4 (Algorithms): Heaps, Priority Queues, Binary Heap Operations, and Time/Space Complexity Analysis.

---

### Question 1
**Syllabus Line:** Binary Heaps — Heap Insertions and Heapify Operations

**Question:**  
Consider an initially empty Max-Heap stored as a 1-based array. The following elements are inserted one by one in sequence: `[12, 25, 8, 30, 15, 40]`. What is the final array representation of the Max-Heap after all insertions are complete?

- **(A)** `[40, 25, 30, 12, 15, 8]`
- **(B)** `[40, 30, 25, 12, 15, 8]`
- **(C)** `[40, 25, 30, 8, 15, 12]`
- **(D)** `[40, 30, 25, 15, 12, 8]`

**Answer:** (A) `[40, 25, 30, 12, 15, 8]`

**Step-by-Step Solution:**
1. Insert 12: Heap = `[12]`
2. Insert 25: Heap = `[12, 25]`. Bubble up 25 (25 > 12) $\rightarrow$ `[25, 12]`
3. Insert 8: Heap = `[25, 12, 8]` (8 < 25, no swap)
4. Insert 30: Heap = `[25, 12, 8, 30]`. Parent of index 4 is index 2 (12). 30 > 12 $\rightarrow$ swap $\rightarrow$ `[25, 30, 8, 12]`. Parent of index 2 is index 1 (25). 30 > 25 $\rightarrow$ swap $\rightarrow$ `[30, 25, 8, 12]`
5. Insert 15: Heap = `[30, 25, 8, 12, 15]`. Parent of index 5 is index 2 (25). 15 < 25 (no swap)
6. Insert 40: Heap = `[30, 25, 8, 12, 15, 40]`. Parent of index 6 is index 3 (8). 40 > 8 $\rightarrow$ swap $\rightarrow$ `[30, 25, 40, 12, 15, 8]`. Parent of index 3 is index 1 (30). 40 > 30 $\rightarrow$ swap $\rightarrow$ `[40, 25, 30, 12, 15, 8]`

---

### Question 2
**Syllabus Line:** Binary Heaps — Extract-Min / Delete Root Operation

**Question:**  
A Min-Heap is stored in a 1-based array as `[4, 9, 7, 18, 14, 11, 12]`. What is the state of the array after performing one `Extract-Min` operation?

- **(A)** `[7, 9, 11, 18, 14, 12]`
- **(B)** `[7, 9, 12, 18, 14, 11]`
- **(C)** `[7, 14, 9, 18, 12, 11]`
- **(D)** `[9, 14, 7, 18, 11, 12]`

**Answer:** (A) `[7, 9, 11, 18, 14, 12]`

**Step-by-Step Solution:**
1. Root is 4 (minimum element). Replace root with last element (12): Array becomes `[12, 9, 7, 18, 14, 11]`.
2. Heapify-Down from root index 1 (value 12):
   - Left child index 2 = 9, Right child index 3 = 7.
   - Smallest among root (12), left (9), right (7) is right child (7 at index 3).
   - Swap 12 and 7 $\rightarrow$ Array becomes `[7, 9, 12, 18, 14, 11]`.
3. Continue Heapify-Down at index 3 (value 12):
   - Left child index 6 = 11. Right child index 7 (does not exist).
   - Smallest between node (12) and left child (11) is left child (11).
   - Swap 12 and 11 $\rightarrow$ Array becomes `[7, 9, 11, 18, 14, 12]`.

---

### Question 3
**Syllabus Line:** Algorithms — Build-Heap Time Complexity Analysis

**Question:**  
What is the exact tight bound on the number of key comparisons required to build a Max-Heap of $n$ elements using Floyd’s bottom-up `Build-Heap` algorithm in the worst case?

- **(A)** $\Theta(n \log_2 n)$
- **(B)** $\Theta(n)$
- **(C)** $\Theta(n^2)$
- **(D)** $\Theta(\log_2 n)$

**Answer:** (B) $\Theta(n)$

**Step-by-Step Solution:**
1. Floyd’s `Build-Heap` calls `Max-Heapify` starting from index $\lfloor n/2 \rfloor$ down to 1.
2. Height of tree $h = \lfloor \log_2 n \rfloor$. The maximum number of nodes at height $h$ is $\lceil n / 2^{h+1} \rceil$.
3. Total work done: $T(n) = \sum_{h=0}^{\lfloor \log_2 n \rfloor} \frac{n}{2^{h+1}} O(h) = O\left(n \sum_{h=0}^{\infty} \frac{h}{2^h}\right)$.
4. The infinite series $\sum_{h=0}^{\infty} \frac{h}{2^h}$ converges to 2.
5. Therefore, $T(n) = O(2n) = \Theta(n)$.

---

### Question 4
**Syllabus Line:** Heap Properties and Array Indexing

**Question:**  
In a 0-based indexing scheme, if an element in a complete binary heap is stored at array index $i$, what are the indices of its left child, right child, and parent (for $i > 0$)?

- **(A)** Left: $2i+1$, Right: $2i+2$, Parent: $\lfloor (i-1)/2 \rfloor$
- **(B)** Left: $2i$, Right: $2i+1$, Parent: $\lfloor i/2 \rfloor$
- **(C)** Left: $2i+2$, Right: $2i+3$, Parent: $\lfloor (i-2)/2 \rfloor$
- **(D)** Left: $2i+1$, Right: $2i+2$, Parent: $\lfloor i/2 \rfloor - 1$

**Answer:** (A) Left: $2i+1$, Right: $2i+2$, Parent: $\lfloor (i-1)/2 \rfloor$

**Step-by-Step Solution:**
1. For 1-based indexing: Root is 1. Left child = $2i$, Right child = $2i+1$, Parent = $\lfloor i/2 \rfloor$.
2. Converting to 0-based indexing (shift index $i \to i+1$):
   - Left child = $2(i+1) - 1 = 2i + 1$
   - Right child = $2(i+1) = 2i + 2$
   - Parent = $\lfloor ((i+1)/2) \rfloor - 1 = \lfloor (i-1)/2 \rfloor$

---

### Question 5
**Syllabus Line:** Priority Queues — Selection & Heap Bounds

**Question:**  
What is the worst-case time complexity to find the $k$-th smallest element in an unsorted array of size $n$ using a Min-Heap constructed via `Build-Heap`?

- **(A)** $O(n + k \log n)$
- **(B)** $O(k + n \log k)$
- **(C)** $O(n \log k)$
- **(D)** $O(n k)$

**Answer:** (A) $O(n + k \log n)$

**Step-by-Step Solution:**
1. Building a Min-Heap from the array of size $n$ takes $O(n)$ time using Floyd's algorithm.
2. To extract the $k$-th smallest element, we execute `Extract-Min` operation $k$ times.
3. Each `Extract-Min` call takes $O(\log n)$ time in a heap of size $n$.
4. Total time for $k$ extractions = $O(k \log n)$.
5. Total combined worst-case time complexity = $O(n) + O(k \log n) = O(n + k \log n)$.

---

### Question 6
**Syllabus Line:** Binary Heap Operations — Arbitrary Key Deletion

**Question:**  
Consider a Max-Heap of size $n$. What is the worst-case time complexity to delete an element at an arbitrary index $i$ (where $1 \le i \le n$) if the index $i$ is already known?

- **(A)** $O(1)$
- **(B)** $O(\log n)$
- **(C)** $O(n)$
- **(D)** $O(n \log n)$

**Answer:** (B) $O(\log n)$

**Step-by-Step Solution:**
1. To delete node at index $i$:
   - Replace element at index $i$ with the last element in the heap array (index $n$).
   - Reduce heap size by 1.
2. The replacement element may violate Max-Heap properties either with its parent or its children:
   - If key > parent key: Bubble up toward root $\rightarrow$ takes at most $O(\log n)$ steps.
   - If key < children keys: Heapify down toward leaves $\rightarrow$ takes at most $O(\log n)$ steps.
3. Thus, worst-case time complexity is $O(\log n)$.

---

### Question 7 (Numerical Answer Type)
**Syllabus Line:** Binary Heaps — Internal and Leaf Node Count

**Question:**  
A complete binary Max-Heap contains 100 elements. How many leaf nodes are present in this heap?

**Answer:** 50

**Step-by-Step Solution:**
1. In any complete binary tree of $n$ elements stored in a array:
   - Non-leaf (internal) nodes are at indices $1$ to $\lfloor n/2 \rfloor$.
   - Leaf nodes are at indices $\lfloor n/2 \rfloor + 1$ to $n$.
2. Here $n = 100$.
3. Internal nodes = $\lfloor 100 / 2 \rfloor = 50$ (indices 1 to 50).
4. Leaf nodes = $100 - 50 = 50$ (indices 51 to 100).

---

### Question 8
**Syllabus Line:** Merging Heaps and Advanced Operations

**Question:**  
Given two separate Max-Heaps of size $N$ and $M$ stored as arrays, what is the most efficient asymptotic time complexity to merge them into a single valid Max-Heap?

- **(A)** $O(N + M)$
- **(B)** $O(N \log M)$
- **(C)** $O(M \log N)$
- **(D)** $O((N+M) \log(N+M))$

**Answer:** (A) $O(N + M)$

**Step-by-Step Solution:**
1. Concatenate the two heap arrays into one array of size $N + M$. Concatenation takes $O(N + M)$ time.
2. Apply Floyd’s `Build-Heap` algorithm on the merged array of size $(N + M)$.
3. `Build-Heap` on an array of size $K$ takes $O(K)$ time.
4. Setting $K = N + M$, total time complexity = $O(N + M) + O(N + M) = O(N + M)$.

---

### Question 9
**Syllabus Line:** Priority Queues — Decrease-Key Operation

**Question:**  
In a standard Binary Min-Heap storing $n$ keys, what is the worst-case time complexity of the `Decrease-Key` operation when given a pointer/index to the target node?

- **(A)** $O(1)$
- **(B)** $O(\log n)$
- **(C)** $O(n)$
- **(D)** $O(n \log n)$

**Answer:** (B) $O(\log n)$

**Step-by-Step Solution:**
1. `Decrease-Key` reduces the key value of node $i$ to a smaller value $v$.
2. Decreasing a value in a Min-Heap can only violate the heap property relative to its ancestors (parents).
3. The node bubbles up by repeatedly swapping with its parent as long as its new key is smaller than its parent's key.
4. The maximum distance from any node to the root is the height of the heap $h = \lfloor \log_2 n \rfloor$.
5. Therefore, the worst-case number of swaps and comparisons is bounded by $O(\log n)$.

---

### Question 10 (Numerical Answer Type)
**Syllabus Line:** Binary Heaps — Height Computation

**Question:**  
What is the height (defined as the number of edges on the longest path from the root to a leaf) of a Binary Heap containing 1023 nodes?

**Answer:** 9

**Step-by-Step Solution:**
1. Height $h$ of a complete binary tree with $n$ nodes is given by $h = \lfloor \log_2 n \rfloor$.
2. Given $n = 1023$:
   - $2^9 = 512 \le 1023 < 1024 = 2^{10}$.
   - $\log_2 1023 \approx 9.9986$.
3. $h = \lfloor 9.9986 \rfloor = 9$.

---

### Content & Verification Metadata
- **Product Target:** GATE CS 2027 Kit (`03-kits/gate-2027/README.md`)
- **Verification Status:** All 10 questions fully solved with step-by-step mathematical proofs.
- **Originality Guarantee:** 100% original scenarios and numerical figures written specifically for GATE CS 2027 preparation.
