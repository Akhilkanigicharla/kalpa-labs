// Word-level difference between two answers (feature 13), by longest common subsequence. Long texts are compared on
// their first 1,500 words so the screen stays fast.
export interface Piece { t: string; k: "same" | "add" | "del" }
export function wordDiff(a: string, b: string, cap = 1500): Piece[] {
  const A = (a.match(/\S+\s*/g) ?? []).slice(0, cap), B = (b.match(/\S+\s*/g) ?? []).slice(0, cap);
  const n = A.length, m = B.length;
  const L = Array.from({ length: n + 1 }, () => new Uint16Array(m + 1));
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) L[i]![j] = A[i]!.trim() === B[j]!.trim() ? L[i + 1]![j + 1]! + 1 : Math.max(L[i + 1]![j]!, L[i]![j + 1]!);
  const out: Piece[] = [];
  const push = (t: string, k: Piece["k"]) => { const last = out.at(-1); if (last?.k === k) last.t += t; else out.push({ t, k }); };
  let i = 0, j = 0;
  while (i < n && j < m) {
    if (A[i]!.trim() === B[j]!.trim()) { push(B[j]!, "same"); i++; j++; }
    else if (L[i + 1]![j]! >= L[i]![j + 1]!) push(A[i++]!, "del");
    else push(B[j++]!, "add");
  }
  while (i < n) push(A[i++]!, "del");
  while (j < m) push(B[j++]!, "add");
  return out;
}
