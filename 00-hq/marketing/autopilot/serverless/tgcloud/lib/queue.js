// Shared rules for the approve-or-skip cards bot on Telegram Serverless.
// The cards themselves are written and sent by 00-hq/marketing/autopilot/autopilot.py (GitHub Actions).
// This code only answers Akhil's taps the moment he makes them and keeps each tap in `kv` until
// autopilot.py pulls it (endpoints/pullTaps) and applies it to the queue in git.

// Only Akhil's own Telegram user id counts (same id as CEO_CHAT_ID in promo-autopilot.yml).
export const BOSS = '1905524851';

// Taps wait at most 30 days (kv's longest ttl), so an unread pile never fills the store.
export const TAP_TTL = 2592000;
export const TAP_PREFIX = 'tap:';

// Commands he can type in the private chat; autopilot.py applies them at its next run.
export const COMMANDS = ['/pause', '/resume', '/status', '/shipoff', '/shipon', '/shipgo', '/shipstatus'];

// Same callback_data shapes as autopilot.py: ap:y|n|r:<post id>, ap:Y|N:<yyyymmdd>, ch:y|n:<chat id>, ld:y|n:<lead key>.
const KINDS = { ap: 'yYnNr', ch: 'yn', ld: 'yn' };

export function parseTap(data) {
  const parts = String(data ?? '').split(':');
  if (parts.length < 3) return null;
  const [kind, act] = parts;
  const key = parts.slice(2).join(':');
  if (!KINDS[kind] || act.length !== 1 || !KINDS[kind].includes(act) || !key || key.length > 60) return null;
  return { kind, act, key };
}

// The short note shown on the tap (answerCallbackQuery) and on the card's one remaining button.
export function noteFor({ kind, act }) {
  if (kind === 'ap') {
    return {
      y: 'Approved: it goes out at its time',
      Y: "Approve all: that day's waiting posts are approved",
      n: 'Skipped',
      N: "Skip all: that day's waiting posts are skipped",
      r: 'A new draft comes next run',
    }[act];
  }
  if (kind === 'ch') return act === 'y' ? 'Channel choice saved' : 'Skipped';
  return act === 'y' ? 'Approved: the reply goes out in the next run' : 'Skipped';
}

// kv keys sort as text, so the update id is zero-padded to keep taps in the order he made them.
export function tapKey(updateId) {
  return TAP_PREFIX + String(Math.max(0, Math.trunc(Number(updateId) || 0))).padStart(14, '0');
}

export function isBoss(user) {
  return String(user?.id ?? '') === BOSS;
}

export function commandOf(text) {
  const cmd = String(text ?? '').trim().toLowerCase().split(/\s+/)[0].split('@')[0];
  const flat = cmd.startsWith('/ship') ? cmd.replace(/_/g, '') : cmd;
  return COMMANDS.includes(flat) ? flat : null;
}

export function nowUnix() {
  return Math.floor(Date.now() / 1000);
}
