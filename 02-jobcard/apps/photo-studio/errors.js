/* Error tracking (row 53, 18 Dec 2026): a browser error in the app sends /api/chat one small report: kind, message, file
   and line, never the photo, never a query string, at most 3 per visit. The site's chat function scrubs emails and numbers. */
(function () {
  var sent = 0;
  function report(kind, msg, file, line, col) {
    if (sent++ >= 3) return;
    try {
      fetch('/api/chat', { method: 'POST', keepalive: true, headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ type: 'client_error', app: 'photo', kind: kind, msg: String(msg || '').slice(0, 300),
          file: String(file || '').split('?')[0].split('#')[0].split('/').pop(), line: line | 0, col: col | 0 }) }).catch(function () {});
    } catch (e) { /* reporting must never break the app */ }
  }
  addEventListener('error', function (e) { if (e && e.message) report('error', e.message, e.filename, e.lineno, e.colno); });
  addEventListener('unhandledrejection', function (e) { var r = e && e.reason; report('rejection', (r && r.message) || r, '', 0, 0); });
})();
