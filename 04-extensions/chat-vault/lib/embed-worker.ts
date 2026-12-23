// Web Worker for meaning search: runs the small sentence model on this computer so the vault never freezes.
// The model files come from this extension's own storage (downloaded once, when the person turned the feature on);
// the ONNX runtime is bundled with the extension (public/ort). No code is loaded from the internet.
import { env, pipeline } from "@huggingface/transformers";
import { kvGet } from "./db";
import { MODEL } from "./semantic";

env.allowLocalModels = false;
env.useBrowserCache = false;
env.useCustomCache = true;
env.customCache = {
  async match(req: string | Request) {
    const url = typeof req === "string" ? req : req.url;
    const file = url.split("/resolve/main/")[1];
    const blob = file ? await kvGet<Blob>(`semantic.file.${file}`) : undefined;
    return blob ? new Response(blob) : undefined;
  },
  async put() {},
} as never;
const onnx = env.backends.onnx as { wasm?: { wasmPaths?: unknown; numThreads?: number } };
if (onnx.wasm) {
  onnx.wasm.wasmPaths = { wasm: new URL("/ort/ort-wasm-simd-threaded.wasm", self.location.origin).href, mjs: new URL("/ort/ort-wasm-simd-threaded.mjs", self.location.origin).href };
  onnx.wasm.numThreads = 1;   // extension pages aren't cross-origin isolated, so one thread
}

let run: Promise<(t: string[], o: object) => Promise<{ data: Float32Array; dims: number[] }>> | null = null;
self.onmessage = async (e: MessageEvent<{ id: number; texts: string[] }>) => {
  const { id, texts } = e.data;
  try {
    run ??= pipeline("feature-extraction", MODEL, { dtype: "q8" }) as never;
    const out = await (await run)(texts, { pooling: "mean", normalize: true });
    const dim = out.dims.at(-1) ?? 384;
    const vecs = texts.map((_, i) => out.data.slice(i * dim, (i + 1) * dim));
    (self as unknown as Worker).postMessage({ id, vecs }, vecs.map((v) => v.buffer));
  } catch (err) {
    run = null;
    (self as unknown as Worker).postMessage({ id, error: String((err as Error)?.message ?? err) });
  }
};
