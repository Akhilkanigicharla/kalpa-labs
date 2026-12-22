// Akhil taps Yes or Skip on a brain card. Saved at once (the brain acts at its next sync, about a minute) and the
// card shows it. A tap from anyone else only stops the spinner.
import { api, kv, BotApiError } from 'sdk';
import { parseTap, isBoss, inboxKey, nowUnix, TTL } from '../lib/front.js';

async function answer(id, text) {
  try {
    await api.answerCallbackQuery({ callback_query_id: id, ...(text ? { text: text.slice(0, 190) } : {}) });
  } catch (e) {
    if (!(e instanceof BotApiError) || e.code !== 400) throw e;
  }
}

export default async function (cq, ctx) {
  if (!isBoss(cq.from)) return answer(cq.id);
  if (cq.data === 'x:x:x') return answer(cq.id, 'Already saved');
  const tap = parseTap(cq.data);
  if (!tap) return answer(cq.id, 'Unknown button');
  await kv.add(inboxKey(ctx.update.update_id), { type: 'tap', data: cq.data, at: nowUnix() }, { ttl: TTL });
  const note = tap.act === 'y' ? 'Yes saved: the brain checks and does it within a minute' : 'Skipped';
  await answer(cq.id, note);
  const msg = cq.message || {};
  if (msg.message_id && msg.chat?.id) {
    try {
      await api.editMessageReplyMarkup({
        chat_id: msg.chat.id,
        message_id: msg.message_id,
        reply_markup: { inline_keyboard: [[{ text: `☑ ${tap.act === 'y' ? 'Yes' : 'Skipped'}`, callback_data: 'x:x:x' }]] },
      });
    } catch (e) {
      if (!(e instanceof BotApiError) || e.code !== 400) throw e;
    }
  }
}
