// Every 30 minutes (tgcloud.jsonc): if the brain on Oracle has not synced for 45 minutes, tell Akhil once; when it is
// back, tell him once. Nothing else: this code cannot heal jobs or run models.
import { api, kv } from 'sdk';
import { BOSS, QUIET_SECONDS, nowUnix, ist } from '../lib/front.js';

export default async function () {
  const last = Number(await kv.get('last_sync')) || 0;
  if (!last) return; // the brain has never run: nothing to watch yet
  const alerted = await kv.get('quiet_alert');
  const quiet = nowUnix() - last > QUIET_SECONDS;
  if (quiet && !alerted) {
    await api.sendMessage({ chat_id: Number(BOSS), text: `⚠️ The Kalpa brain on the Oracle server has not checked in since ${ist(last)}. `
      + 'Your taps and commands are kept here until it is back. To look: GitHub → Actions → brain → Run workflow → status.' });
    await kv.set('quiet_alert', nowUnix());
  } else if (!quiet && alerted) {
    await api.sendMessage({ chat_id: Number(BOSS), text: `✅ The Kalpa brain is back (last check-in ${ist(last)}).` });
    await kv.delete('quiet_alert');
  }
}
