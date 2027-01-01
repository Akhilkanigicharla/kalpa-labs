# Store listing keywords and rules, 13 languages · 23 Dec 2026

What people type around saving and restoring tabs in each language, what rival listings say, the words Chrome
itself uses, and the store rules the new texts follow. Everything below was read on 23 Dec 2026 unless marked.
All of it is data: nothing here was copied into the listing except the plain search words.

## 1. Store rules (official pages)

| Rule | Value | Source (fetched 23 Dec 2026) |
|---|---|---|
| Title length | max 75 characters ("maximum of 75 characters") | developer.chrome.com/docs/extensions/reference/manifest/name |
| Title advice | "Clear and descriptive", "Concise", don't "Stuff the title with keywords" | developer.chrome.com/docs/webstore/best-listing (updated 2024-08-02) |
| House title limit | 45 characters, kept | 04-extensions/PLAN.md; src/tests/v05.test.ts |
| Short description | "132 characters or less", plain text; no "best extension ever", "greatest", "fastest" | best-listing + developer.chrome.com/docs/apps/manifest/description ("no more than 132 characters"). 2 official pages agree |
| Description | "an overview paragraph followed by a short list of main features"; don't "Add unnecessary keywords" | best-listing |
| Keyword spam | "Unnatural repetition of the same keyword more than 5 times"; "Lists of sites/brands/keywords without substantial added value"; "Unattributed or anonymous user testimonials" | developer.chrome.com/blog/policy-update-kwspam-and-circumvention (2021-09-27) |
| Brands and repeats | "keep instances of a specific keyword to under 5"; list no more than five brands | developer.chrome.com/docs/webstore/program-policies/spam-faq |
| Misleading metadata | no "misleading, inaccurate, incomplete … out of date" title, description, screenshots | developer.chrome.com/docs/webstore/program-policies/listing-requirements (2024-07-10) |
| Ratings/installs | no "inflating product ratings, reviews, or install counts by illegitimate means" | developer.chrome.com/docs/webstore/program-policies/spam-and-abuse (2022-11-01) |
| Screenshots | 1280×800 or 640×400, at least 1, "preferably the maximum allowed five"; "should not use too much text" | best-listing; cws-dashboard-listing ("up to 5 total"). 2 official pages agree |
| Per-language listing | "provide a description, screenshots, and promotional video in the locales your extension supports" | developer.chrome.com/docs/webstore/cws-dashboard-listing (2020-12-07) |
| Title and summary come from the package | the dashboard covers what "isn't included in the metadata of the manifest"; live check: the Romanian store page shows the summary from the 2.6.0 `_locales/ro` file | cws-dashboard-listing + live store page (2 sources) |

The full description has no length limit on these pages (unverified; the new texts are 1,400–3,000 characters).

## 2. What people search (autocomplete)

Google: `suggestqueries.google.com/complete/search?client=firefox&hl=<lang>&q=…`. Bing: `api.bing.com/osjson.aspx?mkt=<market>&query=…`.
Some calls were rate-limited or came back unreadable; those are marked, and the language is then **single-source (Google only)**.

| Locale | Seeds | What came back (top suggestions) | Cross-check |
|---|---|---|---|
| en | save tabs chrome · restore tabs · tab saver | "save tabs chrome extension", "save tabs chrome when closing", "save chrome tabs for later", "restore tabs in chrome", "restore tabs shortcut", "tab saver chrome extension" | Google only (Bing rate-limited) |
| ro | salvare taburi · restaurare taburi · redeschide file chrome · tab-uri chrome · taburi chrome · cum recuperez filele · recuperare file inchise · salveaza filele · grupuri de file | **no suggestions for any Romanian phrase** (only "file chrome" → download/pdf, i.e. the English word "file") | Bing "salvare taburi" also empty: 2 sources agree that Romanian search volume is too low to show. The store's own search can't be read (robots). So the Romanian text follows Chrome's own words (filă) and keeps the English "Tab" in the brand |
| es | guardar pestañas · recuperar pestañas | "guardar pestañas abiertas chrome", "… al cerrar", "recuperar pestañas cerradas chrome" | Bing agrees ("guardar pestañas abiertas chrome", "… al cerrar") |
| de | tabs speichern · tabs wiederherstellen · tab gruppen speichern | "tabs speichern chrome", "tabs speichern beim schließen chrome", "tabs wiederherstellen chrome", "chrome tabgruppen speichern", "… dauerhaft speichern" | Bing agrees ("tabs speichern beim schließen") |
| fr | sauvegarder onglets · restaurer onglets | "sauvegarder onglets ouverts chrome", "restaurer onglets chrome", "restaurer onglets fermés" | Bing agrees ("sauvegarder onglets chrome") |
| pt_BR | salvar abas · recuperar abas | "salvar abas abertas chrome", "salvar abas ao fechar chrome", "recuperar abas fechadas", "recuperar abas perdidas" | Bing agrees ("salvar abas abertas", "salvar abas") |
| it | salvare schede · recuperare schede | "salvare schede aperte chrome", "salvare gruppo schede chrome", recovering closed tabs in Chrome | Google only (Bing rate-limited) |
| ja | タブ 保存 · タブ 復元 | "タブ 保存 chrome", "タブ 保存 拡張機能", "タブ 復元 chrome", "タブ 復元 ショートカット" | Google only (Bing rate-limited) |
| ru | сохранить вкладки · восстановить вкладки | "сохранить вкладки хром", "… chrome расширение", "… после закрытия браузера", "восстановить вкладки хром" | Google only (Bing unreadable) |
| tr | sekmeleri kaydet · sekmeleri geri | "chrome sekmeleri kaydetme", "açık sekmeleri kaydetme", "sekmeleri geri getirme", "sekmeleri geri yükle" | Google only (Bing unreadable) |
| pl | zapisz karty · przywróć karty | "chrome zapisz karty", "przywróć karty chrome", "przywróć zamknięte karty" | Bing returned only "zapisz karty chrome": partial agreement |
| id | simpan tab · cara menyimpan tab chrome · memulihkan tab | "cara menyimpan tab di chrome agar tidak hilang", "cara menyimpan grup tab di chrome", "memulihkan tab chrome" ("simpan tab" alone means savings, "tabungan") | Google only (Bing rate-limited) |
| hi | टैब · chrome tabs save · chrome tab restore | "टैब" → tablets and medicines (off-topic); English seeds → "chrome tab restore extension", "chrome restore tab groups", saving tabs before closing | Google only. Hindi readers search this in English |

What this changed: every title now carries both intents where 45 characters allow (save + restore/recover), in the
searched words; descriptions use "open tabs", "after closing" and "tab groups" naturally once, never as a list.

## 3. Chrome's own words (support.google.com/chrome/answer/10483214, per hl=)

ro filă / file / grup de file · pt-BR **guia** / grupo de guias (people search "abas") · hi टैब / टैब ग्रुप · id tab / grup tab ·
tr sekme / sekme grubu · pl karta / grupa kart · ja タブ / タブグループ · ru вкладка / группа вкладок. (de Tab, es pestaña, fr onglet,
it scheda: the extension's own UI terms, unchanged.) Single source each (Google's help centre is the authority for Chrome's words).

## 4. Rival listings (store pages, read 23 Dec 2026; primary source, one each)

| Listing | Locale shown | Title / summary | Language of text | Users · rating |
|---|---|---|---|---|
| OneTab | ro, pt-BR, ja | "OneTab" · ro "Economisește până la 95% din memorie și redu aglomerația de file"; pt-BR uses "guias" | translated | ro page: 2 mil. · 3,8 |
| Session Buddy | de | "Session Buddy - Tab & Bookmark Manager" | English only (1 language) | 1 Mio. · 3,3 |
| Toby | ja | "Toby: Tab Manager & Session Saver" | English only | 30万 · 4.0 |
| Tab Lifeboat (ours) | ro | summary "Salvează toate filele și grupurile de file dintr-un clic." | 7 languages, v2.6.0 | 5 users · no ratings |

Read: two of the three big rivals are English-only outside English, so a native listing per language is a real gap we can fill.
The store's search page could not be read (robots_disallowed), so no ranking claims are made.

## 5. Every feature in the new texts, checked in the code (04-extensions/src)

Snapshot every 5 min (`entrypoints/background.ts` SNAPSHOT_MINUTES = 5) · save on window close (`windows.onRemoved` → `windowClosed`) ·
big sets reopen asleep (`lib/capture.ts` discard) · What changed? (`lib/diff.ts`) · notes and #tags (`lib/notes.ts`) ·
share by WhatsApp, email, SMS, QR, link; tabs inside the link (`lib/share.ts`, Target list; free 20 / Pro 100 `SHARE_TABS`) ·
import OneTab, Session Buddy, Toby/bookmarks HTML, link list (`lib/importers.ts`, `lib/html-import.ts`) · export Markdown, CSV,
links, bookmarks (`lib/export.ts`) · Alt+Shift+Y (`wxt.config.ts` commands) · Recently deleted 7 days (`lib/store.ts` trash) ·
spaces (`lib/spaces.ts`) · schedules free 1 / Pro 20 (`lib/schedule.ts` SCHEDULES) · focus timer 15–90 min, Pro only
(`lib/schedule.ts` FOCUS_MINUTES, `entrypoints/popup/main.ts` "pro" error) · auto-group rules (`lib/autogroup.ts`) · snooze,
rest, sort by site (`lib/snooze.ts`, `lib/rest.ts`, `lib/sites.ts`) · 6 starter packs (`lib/packs.ts`) · 14-day trial
(`lib/feedback.ts` TRIAL_DAYS) · free keeps the last 3 snapshots (`lib/closed.ts` note, options hint) · 90 days for Pro
(`lib/store.ts` thinning note, `lib/tools.ts`) · 13 languages (`public/_locales`).
Left out on purpose: Google Drive backup (button off until the OAuth client is set up), invite rewards (depend on Pro sales).

## 6. Gaps

- Firecrawl had no credits and the shell could not reach developer.chrome.com or the store, so pages were read with the fetch tool;
  some official pages came from its copy made 22–23 Dec 2026 (dates in the table).
- No search-volume numbers exist for free; autocomplete shows what is typed, not how often.
- Native review of the 12 translations by a speaker is still worth doing before upload (written natively here, not machine-translated,
  but not checked by a person).
