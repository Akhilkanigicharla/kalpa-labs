// Web Worker that turns text into meaning vectors, started by the meaning-search document (entrypoints/meaning), so
// the model runs off the page's main thread. Model files come only from this extension's cache, where they were kept
// after their SHA-256 check (lib/model-files.ts); the ONNX runtime is bundled with the extension (public/ort). No code
// and no model file is loaded from the internet here.
import { env, pipeline } from "@huggingface/transformers";
import { modelCache } from "./model-files";
import { DTYPE, LOCAL_HOST, MODEL_ID, MODEL_REVISION, POOLING } from "./semantic";

env.allowLocalModels = false;
env.allowRemoteModels = true;   // "remote" here is LOCAL_HOST, answered only by modelCache; a miss fails instead of downloading
env.remoteHost = LOCAL_HOST;
env.useBrowserCache = false;
env.useWasmCache = false;
env.useCustomCache = true;
env.customCache = modelCache as never;
// Any file the cache doesn't hold (the library also asks for optional files, e.g. external weights) answers 404 here,
// so it is skipped as "not in this model" instead of a network call to the made-up host ("Failed to fetch" in real Chrome).
(env as { fetch?: unknown }).fetch = async (input: RequestInfo | URL) => {
  const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
  return (await modelCache.match(url)) ?? new Response(null, { status: 404, statusText: "Not in the checked model files" });
};
const onnx = env.backends.onnx as { wasm?: { wasmPaths?: unknown; numThreads?: number } };
if (onnx.wasm) {
  // the plain CPU (SIMD) build; extension pages aren't cross-origin isolated, so one thread
  onnx.wasm.wasmPaths = { wasm: new URL("/ort/ort-wasm-simd-threaded.wasm", self.location.origin).href, mjs: new URL("/ort/ort-wasm-simd-threaded.mjs", self.location.origin).href };
  onnx.wasm.numThreads = 1;
}

type Run = (t: string[], o: object) => Promise<{ data: Float32Array; dims: number[] }>;
let run: Promise<Run> | null = null;
const load = () => (run ??= pipeline("feature-extraction", MODEL_ID, { dtype: DTYPE, revision: MODEL_REVISION, device: "wasm" }) as unknown as Promise<Run>);

self.onmessage = async (e: MessageEvent<{ id: number; texts: string[] }>) => {
  const { id, texts } = e.data;
  try {
    const out = await (await load())(texts, { pooling: POOLING, normalize: true });
    const dim = out.dims.at(-1) ?? 384;
    const vecs = texts.map((_, i) => out.data.slice(i * dim, (i + 1) * dim));
    (self as unknown as Worker).postMessage({ id, vecs }, vecs.map((v) => v.buffer));
  } catch (err) {
    run = null;
    (self as unknown as Worker).postMessage({ id, error: String((err as Error)?.message ?? err) });
  }
};
