// Test only: sends one sample card to Akhil through this bot, so the test bot can be tried with no bot token in GitHub.
// Called like pullTaps (CLI run API, initData.user = Akhil). The sample post id starts with "test-" and matches no real post.
import { api, EndpointError } from 'sdk';
import { BOSS, isBoss } from '../lib/queue.js';

export default async function (input, ctx) {
  if (!isBoss(ctx?.initData?.user)) throw new EndpointError('Not allowed', { code: 'FORBIDDEN' });
  const id = `test-${Math.floor(Date.now() / 1000)}`;
  const card = await api.sendMessage({
    chat_id: BOSS,
    text: '🧪 Test card (Telegram Serverless trial)\nThis is not a real post. Tap any button: the answer should appear at once.',
    reply_markup: { inline_keyboard: [[
      { text: '✅ Post', callback_data: `ap:y:${id}` },
      { text: '⏭ Skip', callback_data: `ap:n:${id}` },
      { text: '🔁 New draft', callback_data: `ap:r:${id}` },
    ]] },
  });
  await api.sendMessage({
    chat_id: BOSS,
    text: 'Test: approve all? (sample only: it matches no real post, nothing is posted)',
    reply_markup: { inline_keyboard: [[
      { text: '✅ Approve all', callback_data: 'ap:Y:test' },
      { text: '⏭ Skip all', callback_data: 'ap:N:test' },
    ]] },
  });
  return { sent: 2, card: card.message_id, id };
}
