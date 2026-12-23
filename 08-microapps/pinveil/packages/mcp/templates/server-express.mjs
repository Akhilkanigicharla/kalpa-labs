// PinVeil server routes for Express. The secret key stays here (env PINVEIL_SECRET_KEY).
// npm install express @kalpalabs/pinveil-node      then: app.use("/api", pinveil)
import express from "express";
import { PinVeil } from "@kalpalabs/pinveil-node";

const pv = new PinVeil(process.env.PINVEIL_SECRET_KEY);
export const pinveil = express.Router();

// Who is entering a PIN comes from YOUR login session, never from the browser's request body.
const currentUser = (req) => req.user && req.user.id ? "u_" + req.user.id : null;
const owners = new Map(); // session id -> user id (use your session store in production)

pinveil.post("/pinveil/session", express.json(), async (req, res) => {
  const user = currentUser(req);
  if (!user) return res.status(401).json({ error: "Log in first." });
  try {
    const s = await pv.sessions.create({ user, mode: "shuffle" });
    owners.set(s.session, user);
    res.json({ session: s.session, token: s.token, pairUrl: s.pair_url });
  } catch (e) { res.status(e.status === 423 ? 423 : 502).json({ error: e.message }); }
});

pinveil.post("/pinveil/result", express.json(), async (req, res) => {
  const user = currentUser(req), session = String(req.body && req.body.session || "");
  if (!user || owners.get(session) !== user) return res.status(404).json({ ok: false });
  owners.delete(session);
  try {
    const v = await pv.verify(session); // the only answer to trust
    const ok = v.result === "match" && v.user === user;
    if (ok) req.session && (req.session.pinVerifiedAt = Date.now());
    res.json({ ok, result: v.result });
  } catch (e) { res.status(502).json({ ok: false }); }
});
