// brain-watch Worker entry. Only the default export: workerd treats every named export of the main module as an
// entrypoint (found in cf-timer, 19 Nov 2026), so all logic lives in lib.js.
import { handleFetch, runCheck } from "./lib.js";

export default {
  fetch: (req, env) => handleFetch(req, env),
  scheduled: (event, env, ctx) => ctx.waitUntil(runCheck(env)),
};
