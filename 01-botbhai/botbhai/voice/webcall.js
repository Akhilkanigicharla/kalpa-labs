// The practice call page: microphone in, the assistant's voice out, over one web socket.
(() => {
  'use strict';
  const RATE = 16000;
  const key = new URLSearchParams(location.search).get('k') || '';
  const $ = (id) => document.getElementById(id);
  const el = { before: $('before'), during: $('during'), after: $('after'), start: $('start'), end: $('end'), again: $('again'),
    setup: $('setup'), live: $('live'), state: $('state'), clock: $('clock'), lvl: $('lvl'), last: $('last'), mid: $('mid'),
    events: $('events'), summary: $('summary'), talk: $('talk'), talkTitle: $('talk-title'), loading: $('loading'),
    problem: $('problem'), afterTitle: $('after-title') };
  let ctx, mic, node, ws, timer, startedAt, playAt = 0, playing = [], replies = [], ended = true;

  const seconds = (ms) => (ms / 1000).toFixed(1) + ' s';
  const median = (a) => { const s = [...a].sort((x, y) => x - y); return s.length ? s[Math.floor((s.length - 1) / 2)] : null; };
  const show = (which) => { for (const k of ['before', 'during', 'after']) el[k].hidden = k !== which; };
  const setState = (state, text) => { el.live.dataset.state = state; if (el.state.textContent !== text) el.state.textContent = text; };

  function problem(text) {
    el.problem.textContent = text;
    el.problem.hidden = !text;
  }

  function card(kind, title, lines) {
    const div = document.createElement('div');
    div.className = 'card ' + kind;
    const b = document.createElement('strong');
    b.textContent = title;
    div.append(b);
    for (const line of lines) { const p = document.createElement('p'); p.className = 'small'; p.textContent = line; div.append(p); }
    return div;
  }

  function stopSound() {
    for (const s of playing) { try { s.stop(); } catch (_) { /* already ended */ } }
    playing = [];
    playAt = 0;
  }

  function play(buf) {
    if (!ctx || buf.byteLength < 2) return;
    const pcm = new Int16Array(buf, 0, Math.floor(buf.byteLength / 2));
    const audio = ctx.createBuffer(1, pcm.length, RATE);
    const out = audio.getChannelData(0);
    for (let i = 0; i < pcm.length; i++) out[i] = pcm[i] / 0x8000;
    const src = ctx.createBufferSource();
    src.buffer = audio;
    src.connect(ctx.destination);
    playAt = Math.max(playAt, ctx.currentTime + 0.06); // a small cushion hides network jitter
    src.start(playAt);
    playAt += audio.duration;
    playing.push(src);
    src.onended = () => {
      playing = playing.filter((s) => s !== src);
      if (!playing.length && !ended) setState('listening', 'Listening');
    };
    setState('speaking', 'Assistant is speaking');
  }

  function onNote(msg) {
    if (msg.type === 'interrupt') { stopSound(); setState('listening', 'Listening'); }
    if (msg.type === 'busy') { problem('Another test call is running, or today\'s test calls are used up. Try again in a few minutes.'); hangUp(false); }
    if (msg.type === 'reply_ms' && Number.isFinite(msg.ms)) {
      replies.push(msg.ms);
      el.last.textContent = seconds(msg.ms);
      el.mid.textContent = seconds(median(replies));
    }
    if (msg.type === 'booked') {
      const d = msg.details || {};
      el.events.append(card('ok', 'Practice booking made', [Object.entries(d).map(([k, v]) => k + ': ' + v).join(' · ')]));
    }
    if (msg.type === 'callback') el.events.append(card('ok', 'Callback noted for the team', [String(msg.reason || '')]));
  }

  async function start() {
    problem('');
    if (!key) return problem('This link is missing its key. Open the full link you were sent.');
    if (!navigator.mediaDevices || !window.AudioWorkletNode) {
      return problem('This browser cannot make the call. Chrome or Safari from the last two years will work.');
    }
    el.start.disabled = true;
    el.start.textContent = 'Asking for the microphone…';
    try {
      mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } });
    } catch (e) {
      el.start.disabled = false;
      el.start.textContent = 'Start the call';
      return problem(e && e.name === 'NotAllowedError'
        ? 'The microphone is blocked for this page. Allow it in the browser\'s site settings, then tap Start again.'
        : 'No microphone was found. Plug in earphones with a mic, or try another browser.');
    }
    try {
      ctx = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: RATE });
      await ctx.resume();
      await ctx.audioWorklet.addModule('/webcall-worklet.js?k=' + encodeURIComponent(key));
    } catch (e) {
      cleanup();
      return problem('The browser could not start its sound engine. Close other tabs that use the microphone and try again.');
    }
    replies = []; el.events.textContent = ''; el.last.textContent = '–'; el.mid.textContent = '–'; ended = false;
    show('during');
    setState('connecting', 'Connecting');
    const proto = location.protocol === 'https:' ? 'wss://' : 'ws://';
    ws = new WebSocket(proto + location.host + '/talk?k=' + encodeURIComponent(key) + '&setup=' + encodeURIComponent(el.setup.value));
    ws.binaryType = 'arraybuffer';
    ws.onopen = () => {
      const srcNode = ctx.createMediaStreamSource(mic);
      node = new AudioWorkletNode(ctx, 'mic-sender');
      node.port.onmessage = (ev) => {
        if (ws && ws.readyState === 1) ws.send(ev.data.pcm);
        el.lvl.style.setProperty('--lvl', (1 + Math.min(1.2, ev.data.peak * 3)).toFixed(2));
      };
      srcNode.connect(node);
      startedAt = Date.now();
      timer = setInterval(() => {
        const s = Math.floor((Date.now() - startedAt) / 1000);
        el.clock.textContent = Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
      }, 500);
      setState('listening', 'Connected. The assistant will greet you.');
    };
    ws.onmessage = (ev) => {
      if (typeof ev.data === 'string') { try { onNote(JSON.parse(ev.data)); } catch (_) { /* not for us */ } } else play(ev.data);
    };
    ws.onerror = () => { if (!ended) problem('The call could not connect. The test window may have closed; ask for a fresh link.'); };
    ws.onclose = () => { if (!ended) hangUp(true); };
  }

  function cleanup() {
    clearInterval(timer);
    stopSound();
    if (node) { node.port.onmessage = null; node.disconnect(); node = null; }
    if (mic) { mic.getTracks().forEach((t) => t.stop()); mic = null; }
    if (ctx) { ctx.close().catch(() => { /* closing a sound engine that is already closed is harmless */ }); ctx = null; }
    el.start.disabled = false;
    el.start.textContent = 'Start the call';
  }

  const OUTCOMES = { booked: 'A booking was made', callback: 'A callback was noted', handed_over: 'Handed to a person',
    failed: 'The call hit a problem', info: 'Questions answered, nothing booked' };

  async function fetchRecord() {
    // The record is written a moment after the line drops, so ask a few times, each with its own time limit.
    for (let i = 0; i < 6; i++) {
      await new Promise((r) => setTimeout(r, 700 + i * 400));
      try {
        const r = await fetch('/summary?k=' + encodeURIComponent(key), { cache: 'no-store', signal: AbortSignal.timeout(5000) });
        const data = r.ok ? await r.json() : null;
        if (data && data.summary) return data;
      } catch (_) { /* not written yet, or the network blinked: the loop asks again */ }
    }
    return null;
  }

  function summaryLines(data) {
    const s = data.summary;
    const timing = s.reply_ms_p50 == null ? 'No reply time was measured on this call.'
      : 'Reply began after ' + seconds(s.reply_ms_p50) + ' in the middle case and ' + seconds(s.reply_ms_p95)
        + ' in the slow case, over ' + s.replies + ' replies.';
    return ['Length: ' + s.seconds + ' seconds · your turns: ' + s.caller_turns, timing,
      'Languages: ' + ((s.languages || []).join(', ') || 'not recorded'),
      s.reason ? 'Reason noted: ' + s.reason : '',
      data.owner_note ? 'Note the owner would get: ' + data.owner_note.replace(/\n/g, ' · ') : ''].filter(Boolean);
  }

  function showTalk(lines) {
    el.talkTitle.hidden = !lines.length;
    for (const line of lines) {
      const li = document.createElement('li');
      li.className = line.who === 'caller' ? 'caller' : 'agent';
      const who = document.createElement('small');
      who.textContent = line.who === 'caller' ? 'You' : 'Assistant';
      li.append(who, document.createTextNode(line.text));
      el.talk.append(li);
    }
  }

  async function showRecord() {
    show('after');
    el.loading.hidden = false; el.summary.textContent = ''; el.talk.textContent = ''; el.talkTitle.hidden = true;
    el.afterTitle.focus();
    const data = await fetchRecord();
    el.loading.hidden = true;
    if (!data) {
      el.summary.append(card('bad', 'The call record did not arrive', ['The call itself may have worked. Make another call to try again.']));
      return;
    }
    const outcome = data.summary.outcome;
    el.summary.append(card(outcome === 'failed' ? 'bad' : 'ok', OUTCOMES[outcome] || String(outcome), summaryLines(data)));
    showTalk(data.transcript || []);
  }

  function hangUp(withRecord) {
    if (ended) return;
    ended = true;
    if (ws && ws.readyState <= 1) ws.close();
    cleanup();
    if (withRecord) showRecord(); else show('before');
  }

  el.start.addEventListener('click', start);
  el.end.addEventListener('click', () => hangUp(true));
  el.again.addEventListener('click', () => { problem(''); show('before'); el.start.focus(); });
  window.addEventListener('pagehide', () => { if (ws && ws.readyState <= 1) ws.close(); });
  window.addEventListener('offline', () => { if (!ended) problem('The internet connection dropped. The call will end.'); });
})();
