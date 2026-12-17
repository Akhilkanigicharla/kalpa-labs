// Telugu first, then Hindi and English. Every key exists in all three (test/web.test.mjs checks).
export const STR = {
  te: { retry: "మళ్ళీ ప్రయత్నించండి", noMatch: "ఈ పేరుతో ఎవరూ లేరు.", noBills: "ఇంకా బిల్లులు లేవు. పని అయ్యాక JobCard WhatsApp నంబర్‌కి వాయిస్ నోట్ పంపండి.", confirmOut: "మళ్ళీ నొక్కితే లాగౌట్", saveFail: "సేవ్ కాలేదు. మళ్ళీ ప్రయత్నించండి.", tabDue: "సర్వీస్", due: "సర్వీస్ రావాల్సినవి", customers: "కస్టమర్లు", bills: "బిల్లులు", record: "రికార్డ్", amc: "AMC ముగుస్తున్నవి",
    remind: "WhatsApp లో గుర్తుచేయండి", call: "కాల్", overdue: "ఆలస్యం", dueOn: "తేదీ", none: "ఈ నెల ఎవరూ లేరు. బిల్‌లో తదుపరి సర్వీస్ తేదీ చెబితే, ఆ కస్టమర్ 30 రోజుల ముందు ఇక్కడ కనిపిస్తారు.", notOpted: "{n} మంది WhatsApp కి ఒప్పుకోలేదు: కస్టమర్ల ట్యాబ్‌లో టిక్ చేయండి.",
    search: "పేరు, ఏరియా లేదా ఫోన్", spent: "మొత్తం", last: "చివరి విజిట్", optIn: "WhatsApp గుర్తుచేయడానికి ఒప్పుకున్నారు", unpaid: "రావాల్సిన డబ్బు", paid: "చెల్లించారు", notPaid: "బాకీ",
    signIn: "ఫోన్ నంబర్‌తో లాగిన్", phone: "మొబైల్ నంబర్", sendCode: "కోడ్ పంపండి", code: "SMS లో వచ్చిన 6 అంకెల కోడ్", verify: "లాగిన్", badPhone: "10 అంకెల మొబైల్ నంబర్ ఇవ్వండి",
    hold: "నొక్కి మాట్లాడండి", stop: "ఆపడానికి నొక్కండి", heard: "నేను విన్నది", offline: "ఇంటర్నెట్ లేదు. జాబితాలు, రికార్డింగ్ కోసం సిగ్నల్ కావాలి.", minutes: "ఈ నెల వాయిస్: {used}/{limit} నిమిషాలు",
    demo: "డెమో: తయారుచేసిన పేర్లు, నంబర్లు", signOut: "లాగౌట్", error: "ఏదో తప్పు జరిగింది. మళ్ళీ ప్రయత్నించండి.", noMic: "ఈ ఫోన్‌లో మైక్ దొరకలేదు.",
    badCode: "కోడ్ సరిగ్గా లేదు లేదా గడువు ముగిసింది. మళ్ళీ టైప్ చేయండి.", wait: "కొత్త కోడ్ కోసం {s} సెకన్లు ఆగండి.", resend: "కోడ్ మళ్ళీ పంపండి",
    saveHint: "ఇది ఇంకా సేవ్ కాలేదు. బిల్ కోసం ఇదే పని JobCard WhatsApp నంబర్‌కి పంపండి.", markPaid: "చెల్లించారు అని గుర్తించండి", markUnpaid: "బాకీ అని మార్చండి",
    profile: "మీ వివరాలు", yourName: "మీ పేరు", business: "షాప్ / బిజినెస్ పేరు (బిల్‌పై వస్తుంది)", save: "సేవ్ చేయండి", needName: "మీ పేరు ఇవ్వండి",
    unpaidOnly: "బాకీ మాత్రమే", latest: "తాజా {n} చూపిస్తున్నాం; మొత్తాలు అన్ని బిల్లులవి." },
  hi: { retry: "फिर कोशिश करें", noMatch: "इस नाम से कोई नहीं मिला।", noBills: "अभी कोई बिल नहीं। काम के बाद JobCard WhatsApp नंबर पर वॉइस नोट भेजें।", confirmOut: "फिर दबाएँ तो लॉग आउट", saveFail: "सेव नहीं हुआ। फिर कोशिश करें।", tabDue: "सर्विस", due: "सर्विस बाकी", customers: "ग्राहक", bills: "बिल", record: "रिकॉर्ड", amc: "AMC खत्म हो रहे",
    remind: "WhatsApp पर याद दिलाएँ", call: "कॉल", overdue: "देर", dueOn: "तारीख", none: "इस महीने कोई नहीं। बिल में अगली सर्विस बताएँ, तो ग्राहक 30 दिन पहले यहाँ दिखेगा।", notOpted: "{n} ग्राहकों ने WhatsApp की हाँ नहीं कही: ग्राहक टैब में टिक करें।",
    search: "नाम, इलाका या फ़ोन", spent: "कुल", last: "आख़िरी विज़िट", optIn: "WhatsApp रिमाइंडर के लिए हाँ कही", unpaid: "बाकी पैसे", paid: "मिल गया", notPaid: "बाकी",
    signIn: "फ़ोन नंबर से लॉगिन", phone: "मोबाइल नंबर", sendCode: "कोड भेजें", code: "SMS में आया 6 अंकों का कोड", verify: "लॉगिन", badPhone: "10 अंकों का मोबाइल नंबर डालें",
    hold: "दबाकर बोलिए", stop: "रोकने के लिए दबाएँ", heard: "मैंने क्या सुना", offline: "इंटरनेट नहीं है। सूचियों और रिकॉर्डिंग के लिए सिग्नल चाहिए।", minutes: "इस महीने वॉइस: {used}/{limit} मिनट",
    demo: "डेमो: बनाए हुए नाम और नंबर", signOut: "लॉग आउट", error: "कुछ गड़बड़ हुई। फिर कोशिश करें।", noMic: "इस फ़ोन में माइक नहीं मिला।",
    badCode: "कोड गलत है या उसका समय निकल गया। फिर से टाइप करें।", wait: "नए कोड के लिए {s} सेकंड रुकें।", resend: "कोड फिर भेजें",
    saveHint: "यह अभी सेव नहीं हुआ। बिल के लिए यही काम JobCard WhatsApp नंबर पर भेजें।", markPaid: "पैसे मिल गए", markUnpaid: "बाकी में बदलें",
    profile: "आपकी जानकारी", yourName: "आपका नाम", business: "दुकान / बिज़नेस का नाम (बिल पर छपेगा)", save: "सेव करें", needName: "अपना नाम डालें",
    unpaidOnly: "सिर्फ़ बाकी", latest: "नए {n} दिख रहे हैं; कुल रकम सभी बिलों की है।" },
  en: { retry: "Try again", noMatch: "No customer matches that.", noBills: "No bills yet. After a job, send a voice note to the JobCard WhatsApp number.", confirmOut: "Tap again to sign out", saveFail: "Couldn't save. Please try again.", tabDue: "Due", due: "Service due", customers: "Customers", bills: "Bills", record: "Record", amc: "AMC ending soon",
    remind: "Remind on WhatsApp", call: "Call", overdue: "overdue", dueOn: "due", none: "Nobody this month. Say the next service date in a job note and the customer shows here 30 days before.", notOpted: "Not agreed to WhatsApp reminders yet: {n}. Tick them in Customers.",
    search: "Name, area or phone", spent: "Total", last: "Last visit", optIn: "Agreed to WhatsApp reminders", unpaid: "Money to collect", paid: "paid", notPaid: "unpaid",
    signIn: "Sign in with your phone", phone: "Mobile number", sendCode: "Send code", code: "6-digit code from the SMS", verify: "Sign in", badPhone: "Enter a 10-digit mobile number",
    hold: "Tap and speak", stop: "Tap to stop", heard: "What I heard", offline: "No internet. Your lists and recording need signal.", minutes: "Voice this month: {used}/{limit} min",
    demo: "Demo: made-up names and numbers", signOut: "Sign out", error: "Something went wrong. Please try again.", noMic: "No microphone found on this phone.",
    badCode: "That code is wrong or has expired. Please type it again.", wait: "Please wait {s} seconds before asking for a new code.", resend: "Send the code again",
    saveHint: "This is not saved yet. To make the bill, send the same job to the JobCard WhatsApp number.", markPaid: "Mark paid", markUnpaid: "Mark unpaid",
    profile: "Your details", yourName: "Your name", business: "Shop / business name (printed on bills)", save: "Save", needName: "Please enter your name",
    unpaidOnly: "Unpaid only", latest: "Showing the newest {n}; totals count every bill." },
};
export const t = (lang, key, vars = {}) => (STR[lang] || STR.te)[key].replace(/\{(\w+)\}/g, (_, k) => vars[k]);
export const pickLang = (nav = "te") => (/^hi/.test(nav) ? "hi" : /^en/.test(nav) ? "en" : "te");
/** Only a language this screen has: a ?lang= from a link or an old profile value never crashes the app (audit 17 Dec, UX 20).
 *  Tenglish / Hinglish technicians read Latin script, so their screen is English (the WhatsApp bot speaks their mix). */
export const okLang = (l) => { const v = String(l || "").toLowerCase(); return v in STR ? v : /-latn$/.test(v) ? "en" : null; };
