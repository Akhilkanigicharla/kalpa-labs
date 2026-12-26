// POST /ledger-peaks/api/pack : the paid Ledger Peaks audit pack for a signed "ledgerpeaks" unlock (see _ledgerpeaks/core.mjs).
// Input cap: readJson() answers null over 2,000 characters (MAX_BODY); the unlock's shape is checked by checkUnlock() in
// _apps/pay-core.mjs. Rate limit: 20 a minute per visitor.
import { packFor } from "./_ledgerpeaks/core.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => packFor(req, { ip: context.ip, store: await appStore() });
export const config = { path: "/ledger-peaks/api/pack", method: "POST" };
