// /pinveil/api/v1/*: PinVeil v2 server-verified PIN entry, business API and owner dashboard (see _pinveil/v2.mjs).
// Contract: 08-microapps/pinveil/spec/API.md. Data model and limits: 08-microapps/pinveil/spec/SERVER.md.
// Rate limits (429) and body caps (413) are inside handle(): 240 requests a minute per IP, 60 sessions a minute per project.
// One env var, PINVEIL_SECRET (32+ characters), set by the owner in Netlify; without it every route but /health answers 503.
// PINVEIL_ADMIN_TOKEN (32+ characters, optional) opens the owner admin routes /admin/* (_pinveil/admin.mjs); unset, they answer 404.
import { handle, apiStore } from "./_pinveil/v2.mjs";

export default async (req, context) => handle(req, {
  ip: context.ip || "?",
  store: await apiStore(),
  secret: process.env.PINVEIL_SECRET,
  adminToken: process.env.PINVEIL_ADMIN_TOKEN,   // optional, 32+ characters: switches on /admin/* (owner admin page); unset = 404
  waitUntil: typeof context.waitUntil === "function" ? (p) => context.waitUntil(p) : undefined,
});
export const config = { path: "/pinveil/api/v1/*" };
