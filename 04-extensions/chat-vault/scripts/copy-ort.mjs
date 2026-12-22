// Copies the ONNX runtime's WebAssembly (MIT, Microsoft) into the extension, so meaning search runs with no remote code.
import { copyFileSync, mkdirSync } from "node:fs";
const from = "node_modules/onnxruntime-web/dist/";
mkdirSync("public/ort", { recursive: true });
for (const f of ["ort-wasm-simd-threaded.wasm", "ort-wasm-simd-threaded.mjs"]) copyFileSync(from + f, `public/ort/${f}`);
console.log("onnx runtime copied to public/ort");
