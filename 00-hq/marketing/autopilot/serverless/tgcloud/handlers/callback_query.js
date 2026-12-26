// Runs the moment Akhil taps Post, Skip, New draft, Approve all, Use this channel or Send reply on a card.
// Before Serverless these taps waited up to 30 minutes for the GitHub Actions run that read getUpdates.
import { api, kv, BotApiError } from 'sdk';
import { parseTap, noteFor, tapKey, isBoss, nowUnix, TAP_TTL } from '../lib/queue.js';

async function answer(id, text) {
  try {
    await api.answerCallbackQuery({ callback_query_id: id, ...(text ? { text: text.slice(0, 190) } : {}) });
  } catch (e) {
    if (!(e instanceof BotApiError) || e.code !== 400) throw e; // 400 = the tap is too old to answer
  }
}

export default async function (cq, ctx) {
  if (!isBoss(cq.from)) return answer(cq.id); // anyone else: the spinner stops, nothing is saved
  const tap = parseTap(cq.data);
  if (!tap) return answer(cq.id, cq.data === 'x:x:x' ? 'Already saved' : 'Unknown button');
  const msg = cq.message || {};
  // add() writes only once per update, so a delivery Telegram repeats is not saved twice.
  await kv.add(tapKey(ctx.update.update_id), {
    type: 'tap',
    data: cq.data,
    chat_id: msg.chat?.id ?? null,
    message_id: msg.message_id ?? null,
    at: nowUnix(),
  }, { ttl: TAP_TTL });
  const note = noteFor(tap);
  await answer(cq.id, note);
  if (msg.message_id && msg.chat?.id) {
    try {
      await api.editMessageReplyMarkup({
        chat_id: msg.chat.id,
        message_id: msg.message_id,
        reply_markup: { inline_keyboard: [[{ text: `☑ ${note}`.slice(0, 60), callback_data: 'x:x:x' }]] },
      });
    } catch (e) {
      if (!(e instanceof BotApiError) || e.code !== 400) throw e; // an old card can't be edited; the tap is saved
    }
  }
}
