// What each framework gets: install lines, files (from ../templates), and the one thing to remember.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const T = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "templates");
const read = (f) => readFileSync(path.join(T, f), "utf8");

const SERVER = {
  express: { install: ["npm install express @kalpalabs/pinveil-node"], file: { template: "server-express.mjs", path: "pinveil/server.mjs" } },
  nextjs: { install: ["npm install @kalpalabs/pinveil-node"], file: { template: "server-nextjs.ts", path: "app/api/pinveil/[action]/route.ts" } },
  flask: { install: ["pip install ./pinveil   # the PinVeil Python package, standard library only"], file: { template: "server-flask.py", path: "pinveil_routes.py" } },
};

export const FRAMEWORKS = {
  html: { client: { template: "client-html.html.tpl", path: "public/pinveil-pad.html", js: "public/pinveil-pad.js" }, server: "express", install: ["Copy dist/pinveil.min.js from @kalpalabs/pinveil to your public folder"] },
  react: { client: { template: "client-react.jsx", path: "src/components/PinPad.jsx" }, server: "express", install: ["npm install @kalpalabs/pinveil"] },
  nextjs: { client: { template: "client-react.jsx", path: "app/components/PinPad.jsx", prefix: '"use client";\n' }, server: "nextjs", install: ["npm install @kalpalabs/pinveil"] },
  vue: { client: { template: "client-vue.vue", path: "src/components/PinPad.vue" }, server: "express", install: ["npm install @kalpalabs/pinveil"] },
  svelte: { client: { template: "client-svelte.svelte", path: "src/lib/PinPad.svelte" }, server: "express", install: ["npm install @kalpalabs/pinveil"] },
  express: { client: { template: "client-html.html.tpl", path: "public/pinveil-pad.html", js: "public/pinveil-pad.js" }, server: "express", install: ["Copy dist/pinveil.min.js from @kalpalabs/pinveil to public/"] },
  flask: { client: { template: "client-html.html.tpl", path: "templates/pinveil_pad.html", js: "static/pinveil-pad.js" }, server: "flask", install: ["Copy dist/pinveil.min.js from @kalpalabs/pinveil to static/", "In templates/pinveil_pad.html change the two script src paths to /static/…"] },
  wordpress: { wordpress: true },
};
export const FRAMEWORK_NAMES = Object.keys(FRAMEWORKS);

export const RULES = [
  "The secret key (pv_secret_…) lives only on your server, in the environment variable PINVEIL_SECRET_KEY. Never in browser code, never in NEXT_PUBLIC_/VITE_ variables.",
  "The browser's done event carries no result. Your server calls /verify and decides; /verify answers once per session.",
  "Take the user id from your own server-side login session, never from the browser's request body.",
];

/** Install lines + files (path relative to the project, content) for one framework. */
export function plan(framework) {
  const f = FRAMEWORKS[framework];
  if (!f) throw new Error("Unknown framework. Use one of: " + FRAMEWORK_NAMES.join(", "));
  if (f.wordpress) {
    return { framework, install: ["Copy the PinVeil plugin folder (packages/wordpress/pinveil) into wp-content/plugins/"], files: [{ path: "PINVEIL-WORDPRESS.md", content: read("wordpress.md") }], env: [], rules: RULES };
  }
  const srv = SERVER[f.server];
  const files = [
    { path: f.client.path, content: (f.client.prefix || "") + read(f.client.template) },
    { path: srv.file.path, content: read(srv.file.template) },
  ];
  if (f.client.js) files.splice(1, 0, { path: f.client.js, content: read("client-pad.js") });
  return { framework, install: [...f.install, ...srv.install], files, env: ["PINVEIL_SECRET_KEY=pv_secret_test_your_key_here"], rules: RULES };
}
