// GET /ledger-peaks/api/prices : live model prices for the Ledger Peaks X-ray (see _ledgerpeaks/core.mjs).
// No input is read; rate limit 60 a minute per visitor; the table is cached 12 h in Blobs and 15 min in browsers.
import { prices, lpStore } from "./_ledgerpeaks/core.mjs";
export default async (req, context) => prices(req, { ip: context.ip, store: await lpStore() });
export const config = { path: "/ledger-peaks/api/prices", method: "GET" };
