// Meaning search: finds "that chat about bread" when the chat says "sourdough". Free for everyone, off until the person
// turns it on. Model: IBM Granite Embedding 97M Multilingual R2 (Apache-2.0; 384-number vectors; enhanced support for
// 52 languages incl. Telugu and Hindi; 60.3 on multilingual MTEB retrieval, best open model under 100M parameters per its
// model card, arXiv 2605.13521), ONNX int8 build from onnx-community. It runs on this computer; chats never leave it.
// Download: four files from one pinned commit, each checked against its SHA-256 before it is kept (lib/model-files.ts).

export const MODEL_ID = "onnx-community/granite-embedding-97m-multilingual-r2-ONNX";
/** The exact commit the files come from (Hub commit of 21 Jun 2026). A new model version needs a new release of the extension. */
export const MODEL_REVISION = "536a9f241cb3f02a9c5995a1e708c784bd274859";
/** Name stored with each learned chat, so switching models re-learns everything instead of mixing vectors. */
export const MODEL_TAG = `granite-97m-r2-int8@${MODEL_REVISION.slice(0, 7)}`;
export const DTYPE = "int8";   // onnx/model_int8.onnx
export const POOLING = "cls";  // the model card: "granite-embedding-97m-multilingual-r2 uses CLS Pooling"

export interface ModelFile { path: string; size: number; sha256: string }
/** Sizes and SHA-256 from the Hub's file list at MODEL_REVISION (LFS ids for the two large files; the two small ones
 *  rebuilt byte for byte and checked against their git blob ids). Checked 23 Dec 2026. */
export const MODEL_FILES: ModelFile[] = [
  { path: "config.json", size: 1215, sha256: "ae74d55a56f779774cb9a8e63d3c2da9ae1af83c00229ffdff43d0b38407a0ee" },
  { path: "tokenizer_config.json", size: 12860, sha256: "6ed69389e30a8ecabfce2f9ebcdf0c908b34056f24d994340f2f216521c057d5" },
  { path: "tokenizer.json", size: 25301671, sha256: "51947676cae1f991fa51c6b9a24e14ee5460e5f0b9f692f13bb3159829d1592a" },
  { path: "onnx/model_int8.onnx", size: 97858099, sha256: "704c1ebca5fbb7cd83ced41827658ac4c9990c64f7f2874d22b78044e5022e22" },
];
export const MODEL_BYTES = MODEL_FILES.reduce((n, f) => n + f.size, 0);
/** The size shown to the person before they say yes. */
export const MODEL_MB = Math.round(MODEL_BYTES / 1e6);
export const fileUrl = (path: string) => `https://huggingface.co/${MODEL_ID}/resolve/${MODEL_REVISION}/${path}`;
/** Where the checked files are kept (Cache API, this extension only). The name carries the revision. */
export const CACHE_NAME = `meaning-model-${MODEL_REVISION.slice(0, 12)}`;
/** The address transformers.js asks its cache for. The host is made up on purpose: if a file were ever missing from the
 *  cache, the library's own download would fail (and is blocked by the page rules) instead of skipping the SHA-256 check. */
export const LOCAL_HOST = "https://meaning-model.invalid/";
export const localUrl = (path: string) => `${LOCAL_HOST}${MODEL_ID}/resolve/${MODEL_REVISION}/${path}`;

/** Reciprocal rank fusion of ranked id lists: score = sum of 1 / (k + rank), k = 60 (Cormack, Clarke & Buettcher, 2009). */
export function rrf(lists: string[][], k = 60): { id: string; score: number }[] {
  const m = new Map<string, number>();
  for (const l of lists) l.forEach((id, r) => { m.set(id, (m.get(id) ?? 0) + 1 / (k + r + 1)); });
  return [...m].map(([id, score]) => ({ id, score })).sort((a, b) => b.score - a.score);
}

/** Messages between the vault page and the meaning-search document (entrypoints/meaning). */
export type MeaningRequest =
  | { type: "meaning:status" }
  | { type: "meaning:download" }
  | { type: "meaning:cancel" }
  | { type: "meaning:learn" }
  | { type: "meaning:query"; text: string; k?: number }
  | { type: "meaning:off" };
export type Phase = "off" | "downloading" | "ready" | "learning" | "error";
export interface MeaningStatus { phase: Phase; done: number; total: number; error?: string; passages?: number; chats?: number }
export interface QueryResult { ids: string[]; scores: number[]; ms: number }
