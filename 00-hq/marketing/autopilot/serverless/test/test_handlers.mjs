// Offline tests for the Serverless cards bot: node --import ./test/register.mjs ./test/test_handlers.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readdirSync, readFileSync } from 'node:fs';
import * as sdk from './sdk-mock.mjs';
import callbackQuery from '../tgcloud/handlers/callback_query.js';
import message from '../tgcloud/handlers/message.js';
import myChatMember from '../tgcloud/handlers/my_chat_member.js';
import pullTaps from '../tgcloud/endpoints/pullTaps.js';
import testCard from '../tgcloud/endpoints/testCard.js';
import { parseTap, tapKey, commandOf, BOSS } from '../tgcloud/lib/queue.js';

const boss = { id: Number(BOSS) };
const ctxFor = (update_id) => ({ update: { update_id } });
const card = { message_id: 77, chat: { id: Number(BOSS) } };
const asBoss = { initData: { user: boss } };

test('parseTap accepts only the shapes autopilot.py sends', () => {
  assert.deepEqual(parseTap('ap:y:20261223-tg-0'), { kind: 'ap', act: 'y', key: '20261223-tg-0' });
  assert.deepEqual(parseTap('ap:Y:20261223'), { kind: 'ap', act: 'Y', key: '20261223' });
  assert.deepEqual(parseTap('ch:y:-1001234'), { kind: 'ch', act: 'y', key: '-1001234' });
  for (const bad of ['x:x:x', 'ap:q:1', 'ld:Y:1', 'ap:y:', '', null, 'zz:y:1', 'ap:yy:1']) assert.equal(parseTap(bad), null, String(bad));
});

test('tap keys sort in the order of the updates', () => {
  assert.ok(tapKey(9) < tapKey(10) && tapKey(10) < tapKey(123456789));
  assert.equal(tapKey(5).length, 18);
});

test('commands: only his known commands, autoship spellings folded', () => {
  assert.equal(commandOf('/pause'), '/pause');
  assert.equal(commandOf('/ship_off@KalpaCardsBot'), '/shipoff');
  assert.equal(commandOf('/STATUS'), '/status');
  assert.equal(commandOf('hello'), null);
  assert.equal(commandOf('/start'), null);
});

test('his tap is answered at once, the card shows the result, and the tap is saved once', async () => {
  sdk.reset();
  const cq = { id: 'q1', from: boss, data: 'ap:y:20261223-tg-0', message: card };
  await callbackQuery(cq, ctxFor(1001));
  await callbackQuery(cq, ctxFor(1001)); // Telegram repeats the delivery
  const saved = [...sdk.store.entries()].filter(([k]) => k.startsWith('tap:'));
  assert.equal(saved.length, 1);
  assert.equal(saved[0][1].data, 'ap:y:20261223-tg-0');
  const answers = sdk.calls.filter(([m]) => m === 'answerCallbackQuery');
  assert.equal(answers[0][1].text, 'Approved: it goes out at its time');
  const edit = sdk.calls.find(([m]) => m === 'editMessageReplyMarkup')[1];
  assert.equal(edit.message_id, 77);
  assert.equal(edit.reply_markup.inline_keyboard[0][0].callback_data, 'x:x:x');
});

test("someone else's tap is not saved and gets no note", async () => {
  sdk.reset();
  await callbackQuery({ id: 'q2', from: { id: 42 }, data: 'ap:y:x1', message: card }, ctxFor(1002));
  assert.equal(sdk.store.size, 0);
  assert.deepEqual(sdk.calls, [['answerCallbackQuery', { callback_query_id: 'q2' }]]);
});

test('an old card that cannot be edited still keeps the tap', async () => {
  sdk.reset();
  sdk.failNext.method = 'editMessageReplyMarkup';
  await callbackQuery({ id: 'q3', from: boss, data: 'ap:n:x1', message: card }, ctxFor(1003));
  assert.equal(sdk.store.size, 1);
});

test('a non-400 Bot API error is not swallowed', async () => {
  sdk.reset();
  sdk.failNext.method = 'editMessageReplyMarkup';
  sdk.failNext.code = 429;
  await assert.rejects(callbackQuery({ id: 'q4', from: boss, data: 'ap:n:x1', message: card }, ctxFor(1004)));
  sdk.failNext.code = 400;
});

test('commands are saved and acknowledged; /status answers from the last saved status', async () => {
  sdk.reset();
  const chat = { id: Number(BOSS), type: 'private' };
  await message({ from: boss, chat, text: '/pause' }, ctxFor(2001));
  await message({ from: boss, chat, text: 'hi there' }, ctxFor(2002));
  await message({ from: { id: 9 }, chat: { id: 9, type: 'private' }, text: '/pause' }, ctxFor(2003));
  await message({ from: boss, chat: { id: -5, type: 'group' }, text: '/pause' }, ctxFor(2004));
  sdk.store.set('status_text', 'Paused: no');
  await message({ from: boss, chat, text: '/status' }, ctxFor(2005));
  const taps = [...sdk.store.entries()].filter(([k]) => k.startsWith('tap:')).map(([, v]) => v.text);
  assert.deepEqual(taps, ['/pause', '/status']);
  const texts = sdk.calls.filter(([m]) => m === 'sendMessage').map(([, p]) => p.text);
  assert.match(texts[0], /\/pause is saved/);
  assert.match(texts[1], /Paused: no/);
});

test('channel admin events from him are saved for the channel question', async () => {
  sdk.reset();
  await myChatMember({ from: boss, chat: { id: -100777, type: 'channel', title: 'Kalpa Labs', username: 'kalpalabs' },
    new_chat_member: { status: 'administrator' } }, ctxFor(3001));
  await myChatMember({ from: { id: 3 }, chat: { id: -1, type: 'channel' }, new_chat_member: { status: 'administrator' } }, ctxFor(3002));
  const saved = [...sdk.store.values()];
  assert.equal(saved.length, 1);
  assert.equal(saved[0].chat.username, 'kalpalabs');
});

test('pullTaps: only he can read or clear, oldest first, ack deletes, status saved', async () => {
  sdk.reset();
  await assert.rejects(pullTaps({}, { initData: { user: { id: 5 } } }), (e) => e.parameters.code === 'FORBIDDEN');
  await assert.rejects(pullTaps({}, {}), (e) => e.parameters.code === 'FORBIDDEN');
  for (let i = 0; i < 205; i += 1) await sdk.kv.add(tapKey(10 + i), { type: 'tap', data: `ap:y:p${i}` });
  sdk.store.set('other', 1);
  const first = await pullTaps({ status_text: 'ok' }, asBoss);
  assert.equal(first.taps.length, 205);
  assert.equal(first.taps[0].data, 'ap:y:p0');
  assert.equal(sdk.store.get('status_text'), 'ok');
  const second = await pullTaps({ ack: [...first.taps.map((t) => t.key), 'other', 42] }, asBoss);
  assert.equal(second.cleared, 205);
  assert.equal(second.taps.length, 0);
  assert.equal(sdk.store.get('other'), 1); // only tap keys can be cleared
});

test('testCard sends sample cards that match no real post, only for him', async () => {
  sdk.reset();
  await assert.rejects(testCard({}, { initData: { user: { id: 5 } } }));
  const out = await testCard({}, asBoss);
  assert.equal(out.sent, 2);
  const datas = sdk.calls.flatMap(([, p]) => p.reply_markup.inline_keyboard[0].map((b) => b.callback_data));
  assert.ok(datas.every((d) => /^ap:[yYnNr]:test/.test(d)), datas.join());
});

test('deployed modules import only the SDK and relative .js files (platform rule: no npm packages)', () => {
  const root = new URL('../tgcloud/', import.meta.url);
  const files = ['schema.js', ...['lib', 'handlers', 'endpoints'].flatMap((d) => readdirSync(new URL(`${d}/`, root)).map((f) => `${d}/${f}`))];
  for (const f of files) {
    const src = readFileSync(new URL(f, root), 'utf8');
    for (const [, spec] of src.matchAll(/from\s+'([^']+)'/g)) {
      assert.ok(spec === 'sdk' || spec.startsWith('sdk/') || (spec.startsWith('.') && spec.endsWith('.js')), `${f}: ${spec}`);
    }
    assert.ok(!/setTimeout|process\.env|require\(/.test(src), `${f} uses something the runtime lacks`);
  }
});
