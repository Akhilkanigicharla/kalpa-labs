// kalpa-office: Akhil's private home for the CEO Room and the Kingdom game (25 Dec 2026). No Claude needed, free plan only.
// Everything answers 404 unless this device knows the door, and nothing private leaves without a session. Logic lives in the other files.
import { handle } from "./routes.js";
export default { fetch: (req, env) => handle(req, env) };
