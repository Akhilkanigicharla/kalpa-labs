// 25 Dec 2026 review: a new user with nothing saved yet no longer reads "Your tabs are safe". Until the first
// snapshot or save exists the card says so, with one button that saves now. All 12 languages.
import type { Dict } from "../i18n";

const K = ["Nothing is saved yet", "Save your open tabs once, and Tab Lifeboat can bring them back after a crash or a restart.", "Save my tabs now", "Saving your tabs…", "Saved. Your tabs are safe now."] as const;
const T: Record<string, readonly string[]> = {
  ro: ["Nimic nu este salvat încă", "Salvează o dată filele deschise și Tab Lifeboat le poate aduce înapoi după o blocare sau o repornire.", "Salvează filele acum", "Se salvează filele…", "Salvat. Filele tale sunt acum în siguranță."],
  es: ["Aún no hay nada guardado", "Guarda una vez tus pestañas abiertas y Tab Lifeboat podrá recuperarlas tras un cierre inesperado o un reinicio.", "Guardar mis pestañas ahora", "Guardando tus pestañas…", "Guardado. Tus pestañas ya están a salvo."],
  de: ["Noch nichts gespeichert", "Speichere deine offenen Tabs einmal, dann kann Tab Lifeboat sie nach einem Absturz oder Neustart zurückholen.", "Meine Tabs jetzt speichern", "Deine Tabs werden gespeichert…", "Gespeichert. Deine Tabs sind jetzt sicher."],
  fr: ["Rien n'est encore enregistré", "Enregistrez une fois vos onglets ouverts, et Tab Lifeboat pourra les ramener après un plantage ou un redémarrage.", "Enregistrer mes onglets", "Enregistrement de vos onglets…", "Enregistré. Vos onglets sont maintenant en sécurité."],
  pt: ["Ainda não há nada salvo", "Salve uma vez as suas abas abertas e o Tab Lifeboat poderá trazê-las de volta após uma falha ou reinício.", "Salvar minhas abas agora", "Salvando as suas abas…", "Salvo. As suas abas estão seguras agora."],
  it: ["Ancora niente di salvato", "Salva una volta le schede aperte e Tab Lifeboat potrà riportarle dopo un arresto anomalo o un riavvio.", "Salva ora le mie schede", "Salvataggio delle schede…", "Salvato. Ora le tue schede sono al sicuro."],
  hi: ["अभी कुछ भी सहेजा नहीं गया है", "अपने खुले टैब एक बार सहेजें, फिर क्रैश या रीस्टार्ट के बाद Tab Lifeboat उन्हें वापस ला सकता है।", "मेरे टैब अभी सहेजें", "आपके टैब सहेजे जा रहे हैं…", "सहेज लिया। आपके टैब अब सुरक्षित हैं।"],
  ja: ["まだ何も保存されていません", "開いているタブを一度保存すると、クラッシュや再起動のあとでも Tab Lifeboat が元に戻せます。", "今すぐタブを保存", "タブを保存しています…", "保存しました。タブは安全です。"],
  ru: ["Пока ничего не сохранено", "Сохраните открытые вкладки один раз, и Tab Lifeboat сможет вернуть их после сбоя или перезапуска.", "Сохранить вкладки сейчас", "Сохраняем вкладки…", "Сохранено. Теперь ваши вкладки в безопасности."],
  id: ["Belum ada yang disimpan", "Simpan tab yang terbuka sekali saja, dan Tab Lifeboat bisa mengembalikannya setelah crash atau mulai ulang.", "Simpan tab saya sekarang", "Menyimpan tab Anda…", "Tersimpan. Tab Anda sekarang aman."],
  tr: ["Henüz hiçbir şey kaydedilmedi", "Açık sekmelerinizi bir kez kaydedin; Tab Lifeboat bir çökme ya da yeniden başlatma sonrasında onları geri getirebilir.", "Sekmelerimi şimdi kaydet", "Sekmeleriniz kaydediliyor…", "Kaydedildi. Sekmeleriniz artık güvende."],
  pl: ["Nic jeszcze nie zapisano", "Zapisz raz otwarte karty, a Tab Lifeboat przywróci je po awarii lub ponownym uruchomieniu.", "Zapisz teraz moje karty", "Zapisywanie kart…", "Zapisano. Twoje karty są teraz bezpieczne."],
};
export const V32: Record<string, Dict> = Object.fromEntries(Object.entries(T).map(([l, v]) => [l, Object.fromEntries(K.map((k, i) => [k, v[i] ?? k]))]));
export const V32_KEYS = K;
