// When Akhil makes the bot an admin of a channel, autopilot.py asks him whether Kalpa posts should go there.
import { kv } from 'sdk';
import { tapKey, isBoss, nowUnix, TAP_TTL } from '../lib/queue.js';

export default async function (m, ctx) {
  if (!isBoss(m.from)) return;
  const chat = m.chat || {};
  await kv.add(tapKey(ctx.update.update_id), {
    type: 'member',
    chat: { id: chat.id ?? null, type: chat.type ?? null, title: chat.title ?? '', username: chat.username ?? null },
    status: m.new_chat_member?.status ?? null,
    at: nowUnix(),
  }, { ttl: TAP_TTL });
}
