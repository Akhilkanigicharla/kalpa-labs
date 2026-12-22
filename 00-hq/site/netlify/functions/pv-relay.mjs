// /pinveil/api/relay: PinVeil Phone Veil's encrypted layout relay (see _pinveil/relay.mjs). Rate limit 300 a minute per visitor.
import { relay, pvStore } from "./_pinveil/relay.mjs";
export default async (req, context) => relay(req, { ip: context.ip, store: await pvStore() });
export const config = { path: "/pinveil/api/relay", method: ["GET", "POST"] };
