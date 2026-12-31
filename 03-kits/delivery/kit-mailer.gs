// Kalpa kit mailer: a Google Apps Script web app that emails a buyer their kit link right after a verified payment.
// The site's webhook (00-hq/site/netlify/functions/_kits/webhook.mjs, via deliver.mjs) calls it; nothing else should.
// Why Apps Script (research 17 Dec 2026, see 03-kits/delivery.md): the mail is sent by Gmail itself from the support
// account, so it passes gmail.com's own checks and lands in the inbox; it is free (100 recipients a day on a Gmail account).
// Safety: the caller sends only facts (email, kit name, Google links, payment ID) and this script writes the email itself,
// so a leaked secret cannot be used to send any other text. One email per payment ID (6-hour memory), whatever retries.
// Setup steps for Akhil: 03-kits/delivery.md, "Automatic kit email". Paste this whole file into Code.gs.

var SUPPORT = 'hustlerlobo29@gmail.com';
var LINK = /^https:\/\/(docs|drive)\.google\.com\/[^\s"'<>]{1,400}$/;
var EMAIL = /^[^\s@<>()",;:]{1,64}@[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$/;
var PID = /^pay_[A-Za-z0-9]{6,30}$/;
// Review ask (22 Dec 2026, off until Akhil approves the words and sets REVIEWS_ASK=on in Netlify): the caller may add the
// buyer's own review link. Only a link to our review page for this same payment ID is used; anything else is left out.
// App link (31 Dec 2026): a buyer of a Kalpa app gets a private link that opens it on another phone (site: _apps/mail-link.mjs).
var APP_LINK = /^https:\/\/kalpalabs\.dpdns\.org\/apps\/open\/#[A-Za-z0-9_-]{40,520}\.[A-Za-z0-9_-]{43}$/;
var APP_PID = /^(pay_|pp_|dd_)[A-Za-z0-9]{6,40}$/;
var REVIEW = /^https:\/\/kalpalabs\.dpdns\.org\/review\/\?p=(pay_[A-Za-z0-9]{6,30})&t=[a-f0-9]{32}$/;
var ASK = 'After you have used the kit for a few days, would you tell other buyers what you think? Any rating is welcome, '
  + 'high or low, and it is completely up to you.';
var ASK_NOTE = 'This link is only for your order. You can change or delete your review with it at any time.';

function out_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

function same_(a, b) {                       // compare every character, so timing does not leak the secret
  a = String(a); b = String(b);
  var d = a.length ^ b.length;
  for (var i = 0; i < Math.max(a.length, b.length); i++) d |= (a.charCodeAt(i) || 0) ^ (b.charCodeAt(i) || 0);
  return d === 0;
}

function esc_(s) {
  return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; });
}

function clean_(s, n) { return String(s || '').replace(/[\u0000-\u001f<>]/g, ' ').trim().slice(0, n); }

// One mail with the app's private link. The site counts the mails for one payment (3 at most); this only checks the facts.
function appLink_(b) {
  var to = String(b.to || '').trim().toLowerCase(), pid = String(b.pid || ''), app = clean_(b.app, 80), link = String(b.link || '');
  if (to.length > 254 || !EMAIL.test(to) || !APP_PID.test(pid) || !app || !APP_LINK.test(link)) return out_({ ok: false, error: 'bad_request' });
  if (MailApp.getRemainingDailyQuota() < 1) return out_({ ok: false, error: 'quota' });
  var use = 'It works on 3 devices and for 30 days. It is yours alone, so please don\'t pass it on.';
  var text = ['Hi,', '', 'Thank you for buying ' + app + ' from Kalpa Labs. To use it on another phone or computer, open this link there:', '', link, '', use, '',
    'Payment ID (your receipt): ' + pid, 'Questions? Just reply to this email.', '', 'Kalpa Labs'];
  var html = '<div style="font-family:Arial,sans-serif;font-size:15px;line-height:1.5;color:#1E2A1F;max-width:560px">'
    + '<p>Hi,</p><p>Thank you for buying <b>' + esc_(app) + '</b> from Kalpa Labs. To use it on another phone or computer, open this mail there and press the button.</p>'
    + '<p style="margin:16px 0"><a href="' + esc_(link) + '" style="display:inline-block;background:#2F6A3A;color:#ffffff;padding:12px 20px;border-radius:8px;'
    + 'text-decoration:none;font-weight:bold">Open ' + esc_(app) + '</a></p><p>' + esc_(use) + '</p>'
    + '<p><b>Payment ID (your receipt):</b> ' + esc_(pid) + '</p><p style="font-size:13px;color:#5A6152">Questions? Just reply to this email.</p><p>Kalpa Labs</p></div>';
  MailApp.sendEmail({ to: to, subject: 'Open ' + app + ' on another device', body: text.join('\n'), htmlBody: html, name: 'Kalpa Labs', replyTo: SUPPORT });
  return out_({ ok: true, left: MailApp.getRemainingDailyQuota() });
}

function doPost(e) {
  try {
    var secret = PropertiesService.getScriptProperties().getProperty('KIT_MAIL_SECRET') || '';
    var b = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    if (secret.length < 24 || !same_(b.secret || '', secret)) return out_({ ok: false, error: 'denied' });
    if (b.kind === 'app-link') return appLink_(b);
    var to = String(b.to || '').trim().toLowerCase(), pid = String(b.pid || ''), kit = clean_(b.kit, 80);
    var links = (Array.isArray(b.links) ? b.links : []).slice(0, 8).filter(function (l) { return l && LINK.test(String(l.url)); });
    if (to.length > 254 || !EMAIL.test(to) || !PID.test(pid) || !kit || !links.length) return out_({ ok: false, error: 'bad_request' });
    var rm = REVIEW.exec(String(b.review || '')), review = rm && rm[1] === pid ? rm[0] : '';
    var lock = (typeof LockService !== 'undefined' && LockService.getScriptLock) ? LockService.getScriptLock() : null;
    if (lock) lock.waitLock(10000);
    try {
      var props = PropertiesService.getScriptProperties();
      var cache = CacheService.getScriptCache();
      if (cache.get('sent:' + pid) || (props.getProperty && props.getProperty('sent:' + pid) === '1')) return out_({ ok: true, duplicate: true, left: MailApp.getRemainingDailyQuota() });
      if (MailApp.getRemainingDailyQuota() < 1) return out_({ ok: false, error: 'quota' });

      var text = ['Hi,', '', 'Thank you for buying the ' + kit + ' from Kalpa Labs. Here is your kit:', ''];
      var rows = '';
      links.forEach(function (l) {
        var name = clean_(l.name, 80) || kit;
        text.push(name + ': ' + l.url);
        rows += '<p style="margin:16px 0"><a href="' + esc_(l.url) + '" style="display:inline-block;background:#2F6A3A;color:#ffffff;'
          + 'padding:12px 20px;border-radius:8px;text-decoration:none;font-weight:bold">Open your ' + esc_(name) + '</a></p>'
          + '<p style="margin:0 0 8px;font-size:13px;color:#5A6152">If the button does not work, copy this link: ' + esc_(l.url) + '</p>';
      });
      text = text.concat(['', 'The link opens your own copy in Google Sheets. Keep this email: the link works on any device.', '',
        'Payment ID (your receipt): ' + pid,
        'If the link fails or a formula is wrong, tell us within 7 days of paying. We fix it within 48 hours; if we can\'t, or you prefer, we refund in full.',
        'Questions? Just reply to this email.']);
      if (review) text = text.concat(['', ASK, 'Rate the kit: ' + review, ASK_NOTE]);
      text = text.concat(['', 'Kalpa Labs']);
      var html = '<div style="font-family:Arial,sans-serif;font-size:15px;line-height:1.5;color:#1E2A1F;max-width:560px">'
        + '<p>Hi,</p><p>Thank you for buying the <b>' + esc_(kit) + '</b> from Kalpa Labs. Here is your kit:</p>' + rows
        + '<p>The link opens your own copy in Google Sheets. Keep this email: the link works on any device.</p>'
        + '<p><b>Payment ID (your receipt):</b> ' + esc_(pid) + '</p>'
        + '<p style="font-size:13px;color:#5A6152">If the link fails or a formula is wrong, tell us within 7 days of paying. We fix it within 48 hours; if we can\'t, or you prefer, we refund in full. '
        + 'Questions? Just reply to this email.</p>'
        + (review ? '<p>' + esc_(ASK) + '</p><p><a href="' + esc_(review) + '">Rate the kit</a></p>'
          + '<p style="font-size:13px;color:#5A6152">' + esc_(ASK_NOTE) + '</p>' : '')
        + '<p>Kalpa Labs</p></div>';

      MailApp.sendEmail({ to: to, subject: 'Your Kalpa kit: ' + kit, body: text.join('\n'), htmlBody: html, name: 'Kalpa Labs', replyTo: SUPPORT });
      cache.put('sent:' + pid, '1', 21600);
      if (props.setProperty) props.setProperty('sent:' + pid, '1');
      return out_({ ok: true, left: MailApp.getRemainingDailyQuota() });
    } finally {
      if (lock) lock.releaseLock();
    }
  } catch (err) {
    return out_({ ok: false, error: 'script_error' });   // no details: the caller logs only this word
  }
}

function doGet() { return out_({ ok: false, error: 'use_post' }); }
