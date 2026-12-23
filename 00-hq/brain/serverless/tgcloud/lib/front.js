// Shared rules for the brain's Telegram front (Telegram Serverless). The brain itself runs on the Oracle server
// (00-hq/brain/brain.py); this code only answers at once, keeps what Akhil sends until the brain pulls it, and warns
// him when the brain stops checking in.

// Only Akhil's own Telegram user id counts (CEO_CHAT_ID in the workflows; his private chat id is the same number).
export const BOSS = '1905524851';
export const INBOX = 'in:';
export const TTL = 2592000;          // kv's longest life, 30 days: an unread pile never fills the store
export const QUIET_SECONDS = 2700;    // 45 min without a sync = the brain is down

// Commands that go to the brain (same names as in brain.py). /brain and /queue are answered here from the last snapshot;
// plain text goes to the brain as a question. /status /pause /resume /ship* belong to the marketing autopilot's handlers.
export const FORWARD = ['/plan', '/ask', '/run', '/agents', '/brainpause', '/brainresume', '/help', '/start'];

export function isBoss(user) {
  return String(user?.id ?? '') === BOSS;
}

// The brain's card buttons: bk:y|n:<approval id>
export function parseTap(data) {
  const m = /^bk:([yn]):([A-Za-z0-9_-]{1,40})$/.exec(String(data ?? ''));
  return m ? { act: m[1], id: m[2] } : null;
}

export function commandOf(text) {
  const t = String(text ?? '').trim();
  if (!t) return null;
  if (!t.startsWith('/')) return { cmd: '/ask', rest: t.slice(0, 500) };  // a plain question
  const cmd = t.split(/\s+/)[0].split('@')[0].toLowerCase();
  return { cmd, rest: t.slice(t.split(/\s+/)[0].length).trim().slice(0, 500) };
}

export function inboxKey(updateId) {
  return INBOX + String(Math.max(0, Math.trunc(Number(updateId) || 0))).padStart(14, '0');
}

export function nowUnix() {
  return Math.floor(Date.now() / 1000);
}

export function ist(unix) {
  const d = new Date((Number(unix) + 19800) * 1000);
  return `${String(d.getUTCDate()).padStart(2, '0')} ${['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][d.getUTCMonth()]} `
    + `${String(d.getUTCHours()).padStart(2, '0')}:${String(d.getUTCMinutes()).padStart(2, '0')} IST`;
}

// Outbox items from the brain: text to Akhil only, buttons only of the bk: shape, nothing else.
export function cleanOut(item) {
  const text = String(item?.text ?? '').slice(0, 4000);
  if (!text) return null;
  const buttons = Array.isArray(item?.buttons) ? item.buttons.slice(0, 3) : [];
  const row = buttons.filter((b) => b && typeof b.text === 'string' && parseTap(b.callback_data))
    .map((b) => ({ text: b.text.slice(0, 40), callback_data: b.callback_data }));
  return { text, row };
}
