import { fileURLToPath } from "node:url";
import { defineConfig } from "wxt";
import { BRAND } from "./lib/brand";
import { HOSTS } from "./lib/hosts";

// SearchMyAIChats (name picked by Akhil on 22 Dec 2026). Permissions are the narrowest that do the job (Chrome Web Store policy, read 19 Dec 2026):
//  - host_permissions: only the AI chat sites in lib/hosts.ts, never "all websites" and never "tabs".
//  - storage + unlimitedStorage: the vault lives in this browser (IndexedDB); unlimitedStorage stops Chrome evicting it.
//  - sidePanel: quick save and search beside the chat (no install warning).
//  - history is OPTIONAL: asked only when the person presses "Find chats I've opened" (Chrome warns "Read and change your browsing history").
//  - offscreen: one hidden page runs the meaning-search model in a web worker for every vault tab (no install warning).
//    Its one-time model download goes to huggingface.co and the Hugging Face file servers it redirects to (*.hf.co, e.g.
//    us.aws.cdn.hf.co); those answer with open CORS headers, so no host permission is needed, only the connect-src below.
//  - kalpalabs.dpdns.org is OPTIONAL and asked only when the person restores a Pro payment (it gets a payment id, never a chat).
export default defineConfig({
  // Meaning search: transformers.js asks for ONNX's WebGPU build; give it the plain CPU (WebAssembly SIMD) build instead,
  // whose runtime is copied to public/ort (scripts/copy-ort.mjs), so one small runtime ships and nothing comes from a CDN.
  // (A WebGPU-capable runtime adds 2.5-14 MB and only pays off with a 154-195 MB half-precision model; not shipped.)
  vite: () => ({ resolve: { alias: { "onnxruntime-web/webgpu": fileURLToPath(new URL("./node_modules/onnxruntime-web/dist/ort.wasm.min.mjs", import.meta.url)) } } }),
  manifest: {
    name: BRAND.name,
    // The Chrome Web Store summary (132 characters at most); same words as STORE-LISTING.md, each claim proven in its claims table.
    description: "Save and search your AI chats from ChatGPT, Claude, Gemini and 4 more sites, by words or meaning. Kept in your browser. Free.",
    // E2E_HISTORY=1 only for the end-to-end test build: a test cannot press Chrome's "Allow" box for an optional permission.
    permissions: ["storage", "unlimitedStorage", "sidePanel", "offscreen", ...(process.env.E2E_HISTORY ? (["history"] as const) : [])],
    host_permissions: HOSTS.map((h) => `https://${h}/*`),
    // history: only for "Find chats I've opened" (titles and links of AI chat pages in this browser's own history; no page
    // is read), asked when the person presses the button for it. The Google Drive backup is hidden until it has a Google
    // client ID, so it asks for nothing. The meaning-search model file is fetched from Hugging Face (allowed in connect-src
    // only, it sends open CORS headers). The Privacy screen lists exactly what is declared here.
    optional_permissions: [...(process.env.E2E_HISTORY ? [] : (["history"] as const))],
    optional_host_permissions: ["https://kalpalabs.dpdns.org/*"],
    side_panel: { default_path: "sidepanel.html" },
    // "ai" + space in Chrome's address bar searches the vault (suggestions come from this computer only; no permission)
    omnibox: { keyword: "ai" },
    action: { default_title: BRAND.name },
    commands: {
      "save-chat": { suggested_key: { default: "Alt+Shift+S" }, description: "Save the chat on this page" },
    },
    // Only our own scripts; network only to our licence check (after the person allows it) and the meaning-search model file.
    content_security_policy: {
      extension_pages: "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; object-src 'none'; img-src 'self' data:; connect-src 'self' https://kalpalabs.dpdns.org https://huggingface.co https://*.hf.co; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    },
  },
});
