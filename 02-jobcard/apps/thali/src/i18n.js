// Screen text in English, Telugu, Hindi and Tamil (Tamil added 12 Dec 2026). Telugu, Hindi and Tamil need a native speaker check before launch
// (same rule as Bhasha Kids, C94). Missing keys fall back to English, then to the key itself.
const EN = {
  app: 'Thali', tagline: 'Indian food calorie tracker',
  today: 'Today', log: 'Log', progress: 'Progress', settings: 'Settings',
  breakfast: 'Breakfast', lunch: 'Lunch', snacks: 'Snacks', dinner: 'Dinner',
  kcal_left: 'kcal left', kcal_over: 'kcal over', eaten: 'Eaten', target: 'Target',
  protein: 'Protein', carbs: 'Carbs', fat: 'Fat', fibre: 'Fibre',
  add: 'Add', add_food: 'Add food', add_all: 'Add all', remove: 'Remove', cancel: 'Cancel', save: 'Save', back: 'Back', done: 'Done', change: 'Change',
  empty_meal: 'Nothing logged yet.', empty_day: 'Log your first meal: tap Log, then say or type what you ate.',
  say_or_type: 'Say or type your meal', say_hint: 'Example: "2 idli, 1 katori sambar", "rendu roti, oka katori pappu" or "irandu dosai, oru tumbler kaapi"',
  speak: 'Speak', listening: 'Listening… speak now', no_mic: 'Voice typing is not available in this browser. Type instead.',
  read_meal: 'Read my meal', found: 'We found', not_found: 'Not in our list yet:',
  ask_ai: 'Ask AI to estimate', ai_busy: 'Asking AI…', ai_failed: 'AI is not reachable right now. Pick the food from the list instead.',
  ai_note: 'AI estimate: check the amount.', pro_only: 'Pro feature',
  search_food: 'Search food (English, తెలుగు, हिंदी, தமிழ்)', no_results: 'No match. Add it as your own food.', recent: 'Recent',
  qty: 'How much', unit_g: 'grams', unit_katori: 'katori', unit_plate: 'plate', unit_piece: 'piece', unit_slice: 'slice', unit_glass: 'glass',
  unit_cup: 'cup', unit_tbsp: 'tbsp', unit_tsp: 'tsp', unit_handful: 'handful', unit_scoop: 'scoop',
  oil: 'Oil', oil_less: 'Less oil', oil_home: 'Home style', oil_restaurant: 'Restaurant',
  meal: 'Meal', custom_food: 'Your own food', food_name: 'Food name', kcal_per100: 'kcal per 100 g', grams_eaten: 'Grams eaten',
  approx: 'Values are estimates for home-style food.',
  setup_title: 'Your daily target', setup_intro: 'Four questions. Your answers stay on this phone.',
  age: 'Age', sex: 'Sex', female: 'Female', male: 'Male', height: 'Height (cm)', weight: 'Weight (kg)',
  activity: 'How active are you?', sedentary: 'Mostly sitting', light: 'Light (walks)', moderate: 'Moderate (exercise 3–5 days)', active: 'Very active',
  goal: 'Your goal', lose: 'Lose weight', maintain: 'Stay the same', gain: 'Gain weight',
  glp1_q: 'I take a GLP-1 medicine (semaglutide, tirzepatide)', pregnant_q: 'I am pregnant or breastfeeding',
  see_target: 'See my target', start: 'Start logging',
  err_age: 'Enter an age from 13 to 100.', err_height: 'Enter height in cm, 120 to 230.', err_weight: 'Enter weight in kg, 30 to 250.', err_sex: 'Choose one.',
  note_minor: 'Under 18: we show a maintain target. Talk to a doctor before dieting.',
  note_pregnant: 'Pregnancy or breastfeeding: no weight-loss target. Follow your doctor.',
  note_doctor: 'Your doctor’s advice comes first.', note_floor: 'Raised to the safe minimum for adults.',
  bmi: 'BMI', bmi_under: 'Underweight', bmi_healthy: 'Healthy (Asian range)', bmi_over: 'Overweight (Asian range)', bmi_obese: 'Obese (Asian range)',
  bmr: 'Body at rest', maintain_kcal: 'To stay the same',
  week: 'Last 7 days', avg: 'Average', protein_days: 'Days protein target met', streak: 'day streak',
  weight_log: 'Weight', add_weight: 'Log weight', glp1_diary: 'GLP-1 diary', dose: 'Dose', med: 'Medicine',
  effects: 'How do you feel?', nausea: 'Nausea', low_appetite: 'Low appetite', constipation: 'Constipation', tired: 'Tired', fine: 'Fine',
  note: 'Note', glp1_tip: 'On GLP-1 medicines, eat protein first at each meal and drink water.',
  language: 'Language', veg_only: 'Vegetarian foods only', vrat_mode: 'Fasting (vrat) foods only', theme: 'Theme', auto: 'Auto', light_t: 'Light', dark_t: 'Dark',
  plan: 'Your plan', free: 'Free', trial: 'Free trial', pro: 'Pro', days_left: 'days left',
  price_title: 'Thali Pro: clear price, cancel any time', per_month: '/month', per_year: '/year', save_pct: 'save',
  start_trial: 'Start 7-day free trial', trial_used: 'Your free trial has ended.', pay_soon: 'Payments open at launch. Your trial needs no card.',
  pro_voice_ai: 'AI reads any meal you say, in your language', pro_photo: 'Photo of your plate → calories', pro_glp1: 'GLP-1 mode: protein target and side-effect diary',
  pro_history: 'Full history and trends (free keeps 7 days)', pro_fasting: 'Festival and fasting food lists', pro_export: 'Backup file of all your data',
  free_has: 'Free forever: search, voice logging, daily target, 7 days history.',
  backup: 'Save a copy', restore: 'Restore a copy', delete_all: 'Delete all my data', delete_confirm: 'Delete everything on this phone? This cannot be undone.',
  deleted: 'All data deleted.', restored: 'Copy restored.', restore_bad: 'That file is not a Thali backup.',
  privacy: 'Privacy: your diary stays on this phone. Only when you tap an AI button is that meal text or photo sent to our server to read it, and it is not stored.',
  disclaimer: 'Thali gives general nutrition information, not medical advice. Talk to your doctor about diet changes, especially with diabetes, pregnancy or medicines.',
  storage_off: 'This browser is not saving data (private mode?). Your log will be lost when you close it.',
  offline: 'You are offline. Logging still works.', photo: 'Photo', photo_hint: 'Take a photo of your plate', added: 'Added',
  prev_day: 'Previous day', next_day: 'Next day', history_locked: 'Older days are in Pro.',
};

const TE = {
  app: 'థాలి', tagline: 'భారతీయ ఆహార కేలరీ ట్రాకర్',
  today: 'ఈ రోజు', log: 'నమోదు', progress: 'పురోగతి', settings: 'సెట్టింగ్స్',
  breakfast: 'టిఫిన్', lunch: 'మధ్యాహ్న భోజనం', snacks: 'స్నాక్స్', dinner: 'రాత్రి భోజనం',
  kcal_left: 'కేలరీలు మిగిలాయి', kcal_over: 'కేలరీలు ఎక్కువ', eaten: 'తిన్నది', target: 'లక్ష్యం',
  protein: 'ప్రోటీన్', carbs: 'పిండిపదార్థం', fat: 'కొవ్వు', fibre: 'పీచు',
  add: 'చేర్చు', add_food: 'ఆహారం చేర్చు', add_all: 'అన్నీ చేర్చు', remove: 'తీసివేయి', cancel: 'రద్దు', save: 'సేవ్', back: 'వెనక్కి', done: 'అయింది', change: 'మార్చు',
  empty_meal: 'ఇంకా ఏమీ నమోదు చేయలేదు.', empty_day: 'మొదటి భోజనం నమోదు చేయండి: నమోదు నొక్కి, ఏమి తిన్నారో చెప్పండి లేదా టైప్ చేయండి.',
  say_or_type: 'మీ భోజనం చెప్పండి లేదా టైప్ చేయండి', say_hint: 'ఉదా: "రెండు ఇడ్లీ, ఒక కటోరి సాంబారు"',
  speak: 'మాట్లాడండి', listening: 'వింటున్నాం… ఇప్పుడు చెప్పండి', no_mic: 'ఈ బ్రౌజర్‌లో వాయిస్ టైపింగ్ లేదు. టైప్ చేయండి.',
  read_meal: 'నా భోజనం చదువు', found: 'దొరికినవి', not_found: 'మా జాబితాలో ఇంకా లేవు:',
  search_food: 'ఆహారం వెతకండి', no_results: 'దొరకలేదు. మీ సొంత ఆహారంగా చేర్చండి.', recent: 'ఇటీవల',
  qty: 'ఎంత', oil: 'నూనె', oil_less: 'తక్కువ నూనె', oil_home: 'ఇంటి వంట', oil_restaurant: 'హోటల్',
  meal: 'భోజనం', setup_title: 'మీ రోజువారీ లక్ష్యం', setup_intro: 'నాలుగు ప్రశ్నలు. మీ జవాబులు ఈ ఫోన్‌లోనే ఉంటాయి.',
  age: 'వయస్సు', sex: 'లింగం', female: 'స్త్రీ', male: 'పురుషుడు', height: 'ఎత్తు (సెం.మీ)', weight: 'బరువు (కిలో)',
  goal: 'మీ లక్ష్యం', lose: 'బరువు తగ్గాలి', maintain: 'ఇలాగే ఉండాలి', gain: 'బరువు పెరగాలి',
  see_target: 'నా లక్ష్యం చూపించు', start: 'నమోదు మొదలుపెట్టు', week: 'గత 7 రోజులు', streak: 'రోజుల వరుస',
  weight_log: 'బరువు', language: 'భాష', plan: 'మీ ప్లాన్', free: 'ఉచితం', start_trial: '7 రోజుల ఉచిత ట్రయల్',
  backup: 'కాపీ సేవ్ చేయి', delete_all: 'నా డేటా మొత్తం తొలగించు', added: 'చేర్చాం', photo: 'ఫోటో',
};

const HI = {
  app: 'थाली', tagline: 'भारतीय खाने का कैलोरी ट्रैकर',
  today: 'आज', log: 'दर्ज करें', progress: 'प्रगति', settings: 'सेटिंग्स',
  breakfast: 'नाश्ता', lunch: 'दोपहर का खाना', snacks: 'स्नैक्स', dinner: 'रात का खाना',
  kcal_left: 'कैलोरी बाकी', kcal_over: 'कैलोरी ज़्यादा', eaten: 'खाया', target: 'लक्ष्य',
  protein: 'प्रोटीन', carbs: 'कार्ब्स', fat: 'वसा', fibre: 'फ़ाइबर',
  add: 'जोड़ें', add_food: 'खाना जोड़ें', add_all: 'सब जोड़ें', remove: 'हटाएँ', cancel: 'रद्द करें', save: 'सेव करें', back: 'वापस', done: 'हो गया', change: 'बदलें',
  empty_meal: 'अभी कुछ दर्ज नहीं है।', empty_day: 'पहला खाना दर्ज करें: "दर्ज करें" दबाएँ, फिर बोलें या लिखें कि क्या खाया।',
  say_or_type: 'अपना खाना बोलें या लिखें', say_hint: 'जैसे: "दो रोटी और एक कटोरी दाल"',
  speak: 'बोलें', listening: 'सुन रहे हैं… अब बोलें', no_mic: 'इस ब्राउज़र में बोलकर लिखना नहीं है। लिखकर डालें।',
  read_meal: 'मेरा खाना पढ़ें', found: 'मिला', not_found: 'हमारी सूची में अभी नहीं:',
  search_food: 'खाना खोजें', no_results: 'नहीं मिला। अपना खाना जोड़ें।', recent: 'हाल ही में',
  qty: 'कितना', oil: 'तेल', oil_less: 'कम तेल', oil_home: 'घर जैसा', oil_restaurant: 'होटल',
  meal: 'खाना', setup_title: 'आपका रोज़ का लक्ष्य', setup_intro: 'चार सवाल। आपके जवाब इसी फ़ोन में रहते हैं।',
  age: 'उम्र', sex: 'लिंग', female: 'महिला', male: 'पुरुष', height: 'लंबाई (सेमी)', weight: 'वज़न (किलो)',
  goal: 'आपका लक्ष्य', lose: 'वज़न घटाना', maintain: 'जैसा है वैसा', gain: 'वज़न बढ़ाना',
  see_target: 'मेरा लक्ष्य दिखाएँ', start: 'दर्ज करना शुरू करें', week: 'पिछले 7 दिन', streak: 'दिन लगातार',
  weight_log: 'वज़न', language: 'भाषा', plan: 'आपका प्लान', free: 'मुफ़्त', start_trial: '7 दिन मुफ़्त ट्रायल',
  backup: 'कॉपी सेव करें', delete_all: 'मेरा सारा डेटा मिटाएँ', added: 'जोड़ा गया', photo: 'फ़ोटो',
};

const TA = {
  app: 'தாலி', tagline: 'இந்திய உணவு கலோரி டிராக்கர்',
  today: 'இன்று', log: 'பதிவு', progress: 'முன்னேற்றம்', settings: 'அமைப்புகள்',
  breakfast: 'காலை உணவு', lunch: 'மதிய உணவு', snacks: 'சிற்றுண்டி', dinner: 'இரவு உணவு',
  kcal_left: 'கலோரி மீதம்', kcal_over: 'கலோரி அதிகம்', eaten: 'சாப்பிட்டது', target: 'இலக்கு',
  protein: 'புரதம்', carbs: 'மாவுச்சத்து', fat: 'கொழுப்பு', fibre: 'நார்ச்சத்து',
  add: 'சேர்', add_food: 'உணவு சேர்', add_all: 'எல்லாம் சேர்', remove: 'நீக்கு', cancel: 'ரத்து', save: 'சேமி', back: 'பின்', done: 'முடிந்தது', change: 'மாற்று',
  empty_meal: 'இன்னும் எதுவும் பதிவு செய்யவில்லை.', empty_day: 'முதல் உணவைப் பதிவு செய்யுங்கள்: பதிவு அழுத்தி, என்ன சாப்பிட்டீர்கள் என்று சொல்லுங்கள் அல்லது டைப் செய்யுங்கள்.',
  say_or_type: 'உங்கள் உணவைச் சொல்லுங்கள் அல்லது டைப் செய்யுங்கள்', say_hint: 'உதா: "ரெண்டு இட்லி, ஒரு கிண்ணம் சாம்பார்"',
  speak: 'பேசுங்கள்', listening: 'கேட்கிறோம்… இப்போது பேசுங்கள்', no_mic: 'இந்த பிரவுசரில் குரல் டைப்பிங் இல்லை. டைப் செய்யுங்கள்.',
  read_meal: 'என் உணவைப் படி', found: 'கிடைத்தவை', not_found: 'எங்கள் பட்டியலில் இன்னும் இல்லை:',
  search_food: 'உணவைத் தேடுங்கள்', no_results: 'கிடைக்கவில்லை. உங்கள் சொந்த உணவாகச் சேருங்கள்.', recent: 'சமீபத்தியவை',
  qty: 'எவ்வளவு', oil: 'எண்ணெய்', oil_less: 'குறைந்த எண்ணெய்', oil_home: 'வீட்டுச் சமையல்', oil_restaurant: 'ஹோட்டல்',
  meal: 'உணவு', setup_title: 'உங்கள் தினசரி இலக்கு', setup_intro: 'நான்கு கேள்விகள். உங்கள் பதில்கள் இந்த போனிலேயே இருக்கும்.',
  age: 'வயது', sex: 'பாலினம்', female: 'பெண்', male: 'ஆண்', height: 'உயரம் (செ.மீ)', weight: 'எடை (கிலோ)',
  goal: 'உங்கள் இலக்கு', lose: 'எடை குறைக்க', maintain: 'இப்படியே இருக்க', gain: 'எடை கூட்ட',
  see_target: 'என் இலக்கைக் காட்டு', start: 'பதிவு தொடங்கு', week: 'கடந்த 7 நாட்கள்', streak: 'நாட்கள் தொடர்ச்சி',
  weight_log: 'எடை', language: 'மொழி', plan: 'உங்கள் திட்டம்', free: 'இலவசம்', start_trial: '7 நாள் இலவச சோதனை',
  backup: 'நகல் சேமி', delete_all: 'என் தரவு முழுவதையும் அழி', added: 'சேர்க்கப்பட்டது', photo: 'புகைப்படம்',
};

const DICTS = { en: EN, te: TE, hi: HI, ta: TA };
export const LANGS = [['en', 'English'], ['te', 'తెలుగు'], ['hi', 'हिंदी'], ['ta', 'தமிழ்']];
export const SPEECH_LANG = { en: 'en-IN', te: 'te-IN', hi: 'hi-IN', ta: 'ta-IN' };

export function makeT(lang) {
  const d = DICTS[lang] || EN;
  return (key) => d[key] ?? EN[key] ?? key;
}

export function foodName(food, lang) { return food.names[lang] || food.names.en; }
export const KEYS = Object.keys(EN);
export const _dicts = DICTS;
