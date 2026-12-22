// Akhil's messages in the private chat. /status and /queue are answered here at once from the brain's last snapshot
// (so they work even when the Oracle server is down); other commands wait in kv for the brain.
import { api, kv } from 'sdk';
import { isBoss, commandOf, inboxKey, nowUnix, ist, TTL, QUIET_SECONDS, FORWARD } from '../lib/front.js';

export default async function (message, ctx) {
  if (!isBoss(message.from) || message.chat?.type !== 'private') return;
  const c = commandOf(message.text);
  if (!c) return;
  const say = (text) => api.sendMessage({ chat_id: message.chat.id, text: text.slice(0, 4000) });
  if (c.cmd === '/status' || c.cmd === '/queue') {
    const snap = await kv.get('snapshot');
    if (!snap) return say('No word from the brain yet. It sends its first note when it starts on the Oracle server.');
    const age = nowUnix() - Number(snap.at || 0);
    const quiet = age > QUIET_SECONDS ? `\n\n⚠️ The brain on the Oracle server last checked in at ${ist(snap.at)}. Your taps are kept until it is back.` : '';
    return say(`${c.cmd === '/status' ? snap.status : snap.queue}\n(as of ${ist(snap.at)})${quiet}`);
  }
  if (!FORWARD.includes(c.cmd)) return say('Commands: /status /queue /plan /ask <question> /run <job> /pause /resume');
  await kv.add(inboxKey(ctx.update.update_id), { type: 'cmd', text: `${c.cmd} ${c.rest}`.trim(), at: nowUnix() }, { ttl: TTL });
  return say(`Got it: ${c.cmd} is with the brain, which picks it up within a minute.`);
}
