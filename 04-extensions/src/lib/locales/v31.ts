// 25 Dec 2026 review strings: the settings page groups, the passphrase Show / Hide button, and the popup line for a
// one-time Pro payment that ends (nothing renews). All 12 languages. Kept apart from the big files (size rule).
import type { Dict } from "../i18n";

const K = ["Protect", "Bring in and take out", "Tidy", "Everything", "Show", "Hide", "Show passphrase", "Hide passphrase", "Pro ends on {s} · Details"] as const;
const T: Record<string, readonly string[]> = {
  ro: ["Protejare", "Adu și scoate", "Ordine", "Tot", "Arată", "Ascunde", "Arată fraza-parolă", "Ascunde fraza-parolă", "Pro se încheie pe $1 · Detalii"],
  es: ["Proteger", "Traer y llevar", "Ordenar", "Todo", "Mostrar", "Ocultar", "Mostrar la frase de contraseña", "Ocultar la frase de contraseña", "Pro termina el $1 · Detalles"],
  de: ["Schützen", "Importieren und exportieren", "Aufräumen", "Alles", "Anzeigen", "Verbergen", "Passphrase anzeigen", "Passphrase verbergen", "Pro endet am $1 · Details"],
  fr: ["Protéger", "Importer et exporter", "Ranger", "Tout", "Afficher", "Masquer", "Afficher la phrase secrète", "Masquer la phrase secrète", "Pro se termine le $1 · Détails"],
  pt: ["Proteger", "Trazer e levar", "Organizar", "Tudo", "Mostrar", "Ocultar", "Mostrar a frase-senha", "Ocultar a frase-senha", "O Pro termina em $1 · Detalhes"],
  it: ["Proteggi", "Importa ed esporta", "Riordina", "Tutto", "Mostra", "Nascondi", "Mostra la passphrase", "Nascondi la passphrase", "Pro termina il $1 · Dettagli"],
  hi: ["सुरक्षा", "लाना और ले जाना", "व्यवस्थित करें", "सब कुछ", "दिखाएँ", "छिपाएँ", "पासफ़्रेज़ दिखाएँ", "पासफ़्रेज़ छिपाएँ", "Pro $1 को खत्म होगा · विवरण"],
  ja: ["保護", "取り込みと書き出し", "整理", "すべて", "表示", "隠す", "パスフレーズを表示", "パスフレーズを隠す", "Pro は $1 に終了 · 詳細"],
  ru: ["Защита", "Импорт и экспорт", "Порядок", "Всё", "Показать", "Скрыть", "Показать кодовую фразу", "Скрыть кодовую фразу", "Pro заканчивается $1 · Подробнее"],
  id: ["Lindungi", "Masukkan dan keluarkan", "Rapikan", "Semua", "Tampilkan", "Sembunyikan", "Tampilkan frasa sandi", "Sembunyikan frasa sandi", "Pro berakhir pada $1 · Detail"],
  tr: ["Koru", "İçe ve dışa aktar", "Düzenle", "Hepsi", "Göster", "Gizle", "Parola cümlesini göster", "Parola cümlesini gizle", "Pro $1 tarihinde biter · Ayrıntılar"],
  pl: ["Ochrona", "Przenieś do i z", "Porządek", "Wszystko", "Pokaż", "Ukryj", "Pokaż hasło", "Ukryj hasło", "Pro kończy się $1 · Szczegóły"],
};
export const V31: Record<string, Dict> = Object.fromEntries(Object.entries(T).map(([l, v]) => [l, Object.fromEntries(K.map((k, i) => [k, v[i] ?? k]))]));
