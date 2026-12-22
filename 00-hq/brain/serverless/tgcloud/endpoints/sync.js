// The brain on Oracle calls this every minute through the CLI's run API (Bearer CLI access token, ctx.initData.user =
// Akhil). A Mini App caller would need init data signed for Akhil's own account, so nobody else can read or send.
// input:  { ack: [inbox keys already done], outbox: [{ text, buttons }], snapshot: { status, queue, at } }
// returns { inbox: [{ key, type, data|text, at }], sent, cleared }
import { api, kv, EndpointError, BotApiError } from 'sdk';
import { isBoss, BOSS, INBOX, cleanOut, nowUnix } from '../lib/front.js';

export default async function (input, ctx) {
  if (!isBoss(ctx?.initData?.user)) throw new EndpointError('Not allowed', { code: 'FORBIDDEN' });
  let cleared = 0;
  for (const k of (Array.isArray(input?.ack) ? input.ack : []).slice(0, 200)) {
    if (typeof k === 'string' && k.startsWith(INBOX) && await kv.delete(k)) cleared += 1;
  }
  const snap = input?.snapshot;
  if (snap && typeof snap.status === 'string') {
    await kv.set('snapshot', { status: snap.status.slice(0, 3500), queue: String(snap.queue ?? '').slice(0, 3500), at: Number(snap.at) || nowUnix() });
    await kv.set('last_sync', nowUnix());
  }
  let sent = 0;
  for (const raw of (Array.isArray(input?.outbox) ? input.outbox : []).slice(0, 20)) {
    const m = cleanOut(raw);
    if (!m) continue;
    try {
      await api.sendMessage({ chat_id: Number(BOSS), text: m.text, disable_web_page_preview: true,
        ...(m.row.length ? { reply_markup: { inline_keyboard: [m.row] } } : {}) });
      sent += 1;
    } catch (e) {
      if (!(e instanceof BotApiError)) throw e; // e.g. 403 before Akhil pressed Start: skip, keep going
    }
  }
  const inbox = [];
  let cursor;
  do {
    const page = await kv.entries({ prefix: INBOX, limit: 100, ...(cursor ? { cursor } : {}) });
    for (const [key, value] of page.entries) inbox.push({ key, ...value });
    cursor = page.cursor;
  } while (cursor && inbox.length < 200);
  return { inbox, sent, cleared };
}
