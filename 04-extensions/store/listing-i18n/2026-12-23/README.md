# Tab Lifeboat · store listing in 13 languages · 23 Dec 2026 (draft for Akhil's review)

One file per language: title, short description, detailed description and the five screenshot captions.
Research behind the wording: `../../research/listing-keywords-2026-12-23.md`. Check every file again with
`python3 04-extensions/store/tools/check_listing_i18n.py` (PASS on 23 Dec 2026).

## Summary

Character counts are what Chrome counts (one per letter). Store limits: title 75 (house rule 45, kept), short description 132.

| Locale | Title (chars) | Short description (chars) | Before (title) |
|---|---|---|---|
| en · English | Tab Lifeboat – Auto-save & Restore Tabs (39) | Lost your tabs after a crash or update? Tab Lifeboat saves every window and group every 5 minutes. One-click restore. No account. (129) | Tab Lifeboat – Auto-save Tabs & Tab Groups |
| ro · Română | Tab Lifeboat – Salvează și restaurează filele (45) | Ai pierdut filele după o blocare sau o actualizare? Tab Lifeboat le salvează singur la 5 minute și le aduce înapoi dintr-un clic. (129) | Tab Lifeboat – Auto-salvare file și grupuri |
| es · Español | Tab Lifeboat – Guarda y recupera pestañas (41) | ¿Se cerró Chrome y perdiste tus pestañas? Tab Lifeboat guarda ventanas y grupos cada 5 minutos y los recupera con un clic. (122) | Tab Lifeboat – Autoguardar pestañas y grupos |
| de · Deutsch | Tab Lifeboat – Tabs automatisch speichern (41) | Nach Absturz oder Update alle Tabs weg? Tab Lifeboat sichert Fenster und Gruppen alle 5 Minuten. Mit einem Klick zurück. Ohne Konto. (132) | Tab Lifeboat – Tabs & Gruppen auto-speichern |
| fr · Français | Tab Lifeboat – Sauvegarde auto des onglets (42) | Onglets perdus après un plantage ? Tab Lifeboat sauvegarde fenêtres et groupes toutes les 5 minutes et les restaure en un clic. (127) | Tab Lifeboat – Sauvegarde onglets et groupes |
| pt_BR · Português (Brasil) | Tab Lifeboat – Salve e recupere suas abas (41) | Perdeu as abas depois de uma falha ou atualização? O Tab Lifeboat salva janelas e grupos a cada 5 minutos. Restaure com um clique. (130) | Tab Lifeboat – Autosalvar abas e grupos |
| it · Italiano | Tab Lifeboat – Salva e ripristina le schede (43) | Schede perse dopo un crash o un aggiornamento? Tab Lifeboat salva finestre e gruppi ogni 5 minuti e li riapre con un clic. (122) | Tab Lifeboat – Autosalva schede e gruppi |
| ja · 日本語 | Tab Lifeboat – タブを自動保存してワンクリックで復元 (33) | クラッシュや更新でタブが消えても大丈夫。ウィンドウとタブグループを5分ごとに自動保存し、ワンクリックで復元します。アカウント不要。 (65) | Tab Lifeboat – タブとタブグループを自動保存 |
| ru · Русский | Tab Lifeboat – Сохранить и вернуть вкладки (42) | Пропали вкладки после сбоя или обновления? Tab Lifeboat сам сохраняет окна и группы каждые 5 минут и восстанавливает их в один клик. (132) | Tab Lifeboat – Автосохранение вкладок и групп |
| tr · Türkçe | Tab Lifeboat – Sekmeleri Kaydet ve Geri Getir (45) | Çökmeden sonra sekmeleriniz mi kayboldu? Tab Lifeboat pencereleri ve grupları 5 dakikada bir kaydeder, tek tıkla geri getirir. (126) | Tab Lifeboat – Otomatik Sekme ve Grup Kaydı |
| pl · Polski | Tab Lifeboat – Zapisuj i przywracaj karty (41) | Karty zniknęły po awarii lub aktualizacji? Tab Lifeboat sam zapisuje okna i grupy co 5 minut i przywraca je jednym kliknięciem. (127) | Tab Lifeboat – Autozapis kart i grup kart |
| id · Bahasa Indonesia | Tab Lifeboat – Simpan & Pulihkan Semua Tab (42) | Tab hilang setelah crash atau update? Tab Lifeboat menyimpan jendela dan grup tiap 5 menit, lalu memulihkannya dengan satu klik. (128) | Tab Lifeboat – Simpan Otomatis Tab & Grup Tab |
| hi · हिन्दी | Tab Lifeboat – टैब ऑटो-सेव और रीस्टोर करें (42) | क्रैश या अपडेट के बाद टैब गायब हो गए? Tab Lifeboat हर 5 मिनट में विंडो और ग्रुप अपने-आप सेव करता है और एक क्लिक में वापस लाता है। (129) | Tab Lifeboat – टैब और टैब ग्रुप ऑटो-सेव |

## What changed and why

- **Title and short description now lead with the problem and both search words, save and restore**, in the words
  people type in each language ("recuperar pestañas", "tabs speichern", "przywróć karty", "sekmeleri geri getirme",
  "タブ 保存 / 復元", "сохранить вкладки"…). The old titles said only "auto-save".
- **Detailed description:** one overview paragraph, then a short feature list (Chrome's own advice), written natively
  for each language, not word-for-word from English. Every feature was checked in `04-extensions/src` (list in the
  research file). The share line now names 4 brands at most and the whole text names 4 brands (limit 5). The main
  keyword appears at most 5 times outside the product name (policy: no more than 5). No superlatives, ratings or
  user counts.
- **Fixed a duplicated "Terms:" link** that the old English description had (the new text has one).
- **pt_BR** uses "abas" (what Brazilians search) and names "guias" (Chrome's own word) once.
- **Hindi** keeps Hindi text; Indian searches are mostly in English, which the brand line already covers.
- **Gender:** Polish, Portuguese and Hindi lines that would have assumed the reader's gender were reworded.

## Where each part goes live

| Part | Comes from | How it goes live |
|---|---|---|
| Title, short description | the package: `src/public/_locales/<locale>/messages.json` (`extName`, `extDesc`, changed in this PR) | only with the next package upload (version bump + zip + upload) |
| Detailed description | Developer Dashboard → Store listing → pick the language | paste the "Detailed description" block of `<locale>.md` |
| Screenshots | Developer Dashboard → Store listing → language → Screenshots | upload the 5 PNGs from `../../screenshots-2026-12-23/<locale>/` (1280×800, RGB PNG) |

The dashboard only offers a language once the uploaded package has that `_locales` folder. The live store page
(read 23 Dec 2026) still shows v2.6.0 with 7 languages (de, en, es, fr, pt_BR, ro, hi), so ja, ru, id, it, tr and pl
can be filled in once a package with all 13 `_locales` folders (the current 2.7.x source has them) is uploaded.

## Screenshots

`../../screenshots-2026-12-23/<locale>/screenshot-1-save … -5-private.png`: white canvas, the caption in that
language, and the real extension screen cut from `store/screenshot-N-*-light.png` (made from the built extension).
Made with `python3 -I 04-extensions/store/tools/make_locale_shots.py`. Note: the app picture itself is the English
interface for every language, because the runner here could not download Chromium to re-shoot the app in each
language. To get native-language app pictures: run `npm run test:store` on a machine with Chromium and Chrome's
UI language set per locale (`--lang=<code>`), then run the script again (it reads the light screenshots).
