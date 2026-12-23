import { fileURLToPath } from "node:url";
import { defineConfig } from "wxt";
import { BRAND } from "./lib/brand";
import { HOSTS } from "./lib/hosts";

// SearchMyAIChats (name picked by Akhil on 22 Dec 2026). Permissions are the narrowest that do the job (Chrome Web Store policy, read 19 Dec 2026):
//  - host_permissions: only the AI chat sites in lib/hosts.ts, never "all websites" and never "tabs".
//  - storage + unlimitedStorage: the vault lives in this browser (IndexedDB); unlimitedStorage stops Chrome evicting it.
//  - sidePanel: quick save and search beside the chat (no install warning).
//  - history is OPTIONAL: asked only when the person presses "Find chats I've opened" (Chrome warns "Read and change your browsing history").
//  - kalpalabs.dpdns.org is OPTIONAL and asked only when the person restores a Pro payment (it gets a payment id, never a chat).
export default defineConfig({
  // Meaning search: use ONNX's plain WebAssembly build (no WebGPU), loading its runtime from public/ort, so only one
  // copy of the runtime ships and nothing is fetched from a CDN.
  vite: () => ({ resolve: { alias: { "onnxruntime-web/webgpu": fileURLToPath(new URL("./node_modules/onnxruntime-web/dist/ort.min.mjs", import.meta.url)) } } }),
  manifest: {
    name: BRAND.name,
    description: "Save, search and export your AI chats from ChatGPT, Claude, Gemini and more, privately on your own computer.",
    // E2E_HISTORY=1 only for the end-to-end test build: a test cannot press Chrome's "Allow" box for an optional permission.
    permissions: ["storage", "unlimitedStorage", "sidePanel", ...(process.env.E2E_HISTORY ? (["history"] as const) : [])],
    host_permissions: HOSTS.map((h) => `https://${h}/*`),
    // history: only for "Find chats I've opened" (titles and links of AI chat pages in this browser's own history; no page
    // is read), asked when the person presses the button for it. The Google Drive backup (identity + googleapis) is hidden
    // until it has a Google client ID, so it asks for nothing: the Privacy screen lists exactly what is declared here.
    optional_permissions: [...(process.env.E2E_HISTORY ? [] : (["history"] as const))],
    optional_host_permissions: ["https://kalpalabs.dpdns.org/*", "https://huggingface.co/*", "https://*.hf.co/*"],
    side_panel: { default_path: "sidepanel.html" },
    action: { default_title: BRAND.name },
    commands: {
      "save-chat": { suggested_key: { default: "Alt+Shift+S" }, description: "Save the chat on this page" },
    },
    // Only our own scripts; network only to our licence check (used only after the person allows it).
    content_security_policy: {
      extension_pages: "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; object-src 'none'; img-src 'self' data:; connect-src 'self' https://kalpalabs.dpdns.org https://huggingface.co https://*.hf.co; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    },
  },
});
