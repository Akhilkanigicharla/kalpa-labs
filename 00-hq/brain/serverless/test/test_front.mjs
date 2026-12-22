// Offline tests for the brain's Telegram Serverless front (no network). Run from this folder:
//   node --import ./test/register.mjs --test ./test/test_front.mjs
import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { calls, store, reset } from './sdk-mock.mjs';
import tap from '../tgcloud/handlers/callback_query.js';
import message from '../tgcloud/handlers/message.js';
import sync from '../tgcloud/endpoints/sync.js';
import watchdog from '../tgcloud/tasks/watchdog.js';
import { BOSS, parseTap, cleanOut, inboxKey, nowUnix } from '../tgcloud/lib/front.js';

const boss = { id: Number(BOSS) };
const ctx = (id) => ({ update: { update_id: id } });
const pm = (text, from = boss) => ({ from, chat: { id: from.id, type: 'private' }, text });
beforeEach(() => reset());

test('a tap from Akhil is saved once and answered', async () => {
  const cq = { id: 'q1', from: boss, data: 'bk:y:m184-123', message: { message_id: 7, chat: { id: boss.id } } };
  await tap(cq, ctx(5));
  await tap(cq, ctx(5)); // Telegram repeats a delivery
  assert.equal([...store.keys()].filter((k) => k.startsWith('in:')).length, 1);
  assert.equal(store.get(inboxKey(5)).data, 'bk:y:m184-123');
  assert.ok(calls.some(([m]) => m === 'answerCallbackQuery'));
  assert.ok(calls.some(([m]) => m === 'editMessageReplyMarkup'));
});

test('strangers and odd buttons save nothing', async () => {
  await tap({ id: 'q', from: { id: 42 }, data: 'bk:y:m1-1' }, ctx(1));
  await tap({ id: 'q', from: boss, data: 'ap:y:post1' }, ctx(2));
  await message(pm('/plan', { id: 42 }), ctx(3));
  await message({ from: boss, chat: { id: -100, type: 'group' }, text: '/plan' }, ctx(4));
  assert.equal(store.size, 0);
  assert.equal(parseTap('bk:y:../../x'), null);
});

test('/brain is answered here from the snapshot, with a warning when the brain is quiet', async () => {
  await message(pm('/brain'), ctx(1));
  assert.match(calls.at(-1)[1].text, /No word from the brain yet/);
  store.set('snapshot', { status: 'Money: 0 sales', queue: 'nothing', at: nowUnix() - 4000 });
  await message(pm('/brain'), ctx(2));
  assert.match(calls.at(-1)[1].text, /Money: 0 sales/);
  assert.match(calls.at(-1)[1].text, /last checked in/);
  assert.equal([...store.keys()].filter((k) => k.startsWith('in:')).length, 0); // not forwarded
});

test('brain commands and plain questions wait for the brain; marketing commands are left alone', async () => {
  await message(pm('/ask how many sales this week?'), ctx(9));
  assert.deepEqual(store.get(inboxKey(9)).text, '/ask how many sales this week?');
  assert.match(calls.at(-1)[1].text, /with the brain/);
  await message(pm('which kit sells best?'), ctx(10));
  assert.equal(store.get(inboxKey(10)).text, '/ask which kit sells best?');
  const before = calls.length;
  await message(pm('/status'), ctx(11));
  await message(pm('/shipgo'), ctx(12));
  assert.equal(calls.length, before);
  assert.equal(store.has(inboxKey(11)) || store.has(inboxKey(12)), false);
});

test('sync: only Akhil, sends only to him, clears acked, returns the inbox', async () => {
  await assert.rejects(sync({}, { initData: { user: { id: 42 } } }));
  store.set(inboxKey(1), { type: 'cmd', text: '/plan' });
  store.set(inboxKey(2), { type: 'tap', data: 'bk:n:m1-2' });
  const out = await sync({
    ack: [inboxKey(1), 'snapshot'],
    outbox: [{ text: 'Merge PR 7?', buttons: [{ text: 'Yes', callback_data: 'bk:y:m7-1' }, { text: 'evil', callback_data: 'pay:now' }], chat_id: 999 }, { text: '' }],
    snapshot: { status: 'ok', queue: 'q', at: 100 },
  }, { initData: { user: boss } });
  assert.equal(out.cleared, 1);
  assert.ok(store.has('snapshot')); // only in: keys can be acked
  assert.deepEqual(out.inbox.map((x) => x.key), [inboxKey(2)]);
  const sends = calls.filter(([m]) => m === 'sendMessage');
  assert.equal(sends.length, 1);
  assert.equal(sends[0][1].chat_id, Number(BOSS));
  assert.deepEqual(sends[0][1].reply_markup.inline_keyboard[0].map((b) => b.callback_data), ['bk:y:m7-1']);
});

test('watchdog warns once when the brain is quiet and once when it is back', async () => {
  await watchdog({}, {});
  assert.equal(calls.length, 0); // never ran: nothing to watch
  store.set('last_sync', nowUnix() - 4000);
  await watchdog({}, {});
  await watchdog({}, {});
  assert.equal(calls.filter(([m]) => m === 'sendMessage').length, 1);
  store.set('last_sync', nowUnix());
  await watchdog({}, {});
  assert.match(calls.at(-1)[1].text, /is back/);
  assert.equal(cleanOut({ text: 'x'.repeat(5000) }).text.length, 4000);
});
