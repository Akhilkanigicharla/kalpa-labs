// autopilot.py calls this through the CLI's run API (Bearer CLI access token), with ctx.initData.user = Akhil.
// A Mini App caller would need init data signed for Akhil's own account, so nobody else can read or clear taps.
// input: { ack?: string[] keys already applied (deleted here), status_text?: string shown by /status }
// returns: { taps: [{ key, type, ... }] } oldest first, at most 300
import { kv, EndpointError } from 'sdk';
import { isBoss, TAP_PREFIX } from '../lib/queue.js';

export default async function (input, ctx) {
  if (!isBoss(ctx?.initData?.user)) throw new EndpointError('Not allowed', { code: 'FORBIDDEN' });
  const ack = Array.isArray(input?.ack) ? input.ack : [];
  let cleared = 0;
  for (const k of ack.slice(0, 300)) {
    if (typeof k === 'string' && k.startsWith(TAP_PREFIX) && await kv.delete(k)) cleared += 1;
  }
  if (typeof input?.status_text === 'string' && input.status_text) await kv.set('status_text', input.status_text.slice(0, 4000));
  const taps = [];
  let cursor;
  do {
    const page = await kv.entries({ prefix: TAP_PREFIX, limit: 100, ...(cursor ? { cursor } : {}) });
    for (const [key, value] of page.entries) taps.push({ key, ...value });
    cursor = page.cursor;
  } while (cursor && taps.length < 300);
  return { taps, cleared };
}
