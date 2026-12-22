// Akhil's commands in the private chat: /pause /resume /status and autoship's /shipoff /shipon /shipgo /shipstatus.
// Each is saved for autopilot.py, which applies it at its next run and answers with the full status then.
import { api, kv } from 'sdk';
import { commandOf, tapKey, isBoss, nowUnix, TAP_TTL } from '../lib/queue.js';

export default async function (message, ctx) {
  if (!isBoss(message.from) || message.chat?.type !== 'private') return; // everyone else is ignored, as before
  const cmd = commandOf(message.text);
  if (!cmd) return;
  if (cmd === '/status') {
    const last = await kv.get('status_text');
    await api.sendMessage({ chat_id: message.chat.id, text: last ? `Last known status:\n${last}`.slice(0, 4000) : 'No status saved yet. The next run sends it.' });
  }
  await kv.add(tapKey(ctx.update.update_id), { type: 'cmd', text: cmd, at: nowUnix() }, { ttl: TAP_TTL });
  if (cmd !== '/status') {
    await api.sendMessage({ chat_id: message.chat.id, text: `Got it: ${cmd} is saved. The marketing run applies it within 30 minutes and confirms here.` });
  }
}
