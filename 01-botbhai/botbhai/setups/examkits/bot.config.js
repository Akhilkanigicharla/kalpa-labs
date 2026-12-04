// BotBhai examkits setup — WhatsApp / web / voice conversation config.
// Edit per client in Supabase clients.config (overrides any field here).
module.exports = {
  // quiz questions live in quiz.js
  "id": "examkits",
  "capacity": 30,
  "holidays": [{ "date": "2026-11-08", "name": "Diwali" }],
  "label": "Exam kits",
  "emoji": "📚",
  "business": "Vidya Competitive Academy",
  "address": "2nd Floor, Ashok Nagar X Roads, Hyderabad (classes online + offline)",
  "hours": "Office Mon–Sat 8:00 AM – 8:00 PM · daily quiz 7:00 AM",
  "phone": "+91 90000 00005",
  "greeting": "Hi 📚 Welcome to *{business}*. Take a free 3-question quiz for your exam and get a daily practice question every morning.",
  "menu": [
    {
      "key": "book",
      "label": "Take today's free quiz"
    },
    {
      "key": "prices",
      "label": "Courses, kits & fees"
    },
    {
      "key": "faq:daily",
      "label": "Daily question plan"
    },
    {
      "key": "hours",
      "label": "How it works"
    },
    {
      "key": "human",
      "label": "Free demo class / counsellor"
    }
  ],
  "catalogTitle": "Courses, kits & fees",
  "catalog": [
    {
      "name": "TSPSC Group 2 — 4-month batch",
      "price": "₹18,000 (kit alone ₹199)"
    },
    {
      "name": "SSC CGL — weekend batch",
      "price": "₹12,000 (kit alone ₹149)"
    },
    {
      "name": "RRB NTPC — online batch",
      "price": "₹6,500 (kit alone ₹149)"
    },
    {
      "name": "Bank PO — prelims + mains",
      "price": "₹15,000 (kit alone ₹199)"
    }
  ],
  "bookWord": "quiz",
  "quiz": true,
  "steps": [
    {
      "field": "service",
      "ask": "Which exam are you preparing for?",
      "choices": [
        "TSPSC Group 2",
        "SSC CGL",
        "RRB NTPC",
        "Bank PO"
      ]
    },
    {
      "field": "q1",
      "type": "quiz",
      "n": 0
    },
    {
      "field": "q2",
      "type": "quiz",
      "n": 1
    },
    {
      "field": "q3",
      "type": "quiz",
      "n": 2
    },
    {
      "field": "name",
      "ask": "Nice work! What's your name? I'll send your score card and tomorrow's question.",
      "type": "name"
    }
  ],
  "confirm": "🏆 *Score card — {name}*\n📝 {service}: *{score}/3*\n\n{advice}\n\nReply *2* for courses and fees, or *human* to book a free demo class with a counsellor.",
  "faqs": [
    {
      "id": "daily",
      "k": [
        "daily",
        "daily quiz",
        "roz quiz",
        "every day",
        "morning",
        "subscribe"
      ],
      "a": "📅 You'll get one exam-level question every morning at 7:00 AM, with the answer and a 2-line explanation in the evening. Free forever. Reply STOP any time to unsubscribe."
    },
    {
      "k": [
        "pdf",
        "notes",
        "material",
        "syllabus"
      ],
      "a": "Each kit has the syllabus map, 300+ solved questions, 5 mock tests and a 30-day plan, all as PDF on WhatsApp."
    },
    {
      "k": [
        "refund"
      ],
      "a": "Not happy within 7 days? Full refund, no questions."
    }
  ],
  quizBank: require("./quiz.js"),
  // A73: Telugu and Hindi replies (Claude, 22 Oct 2026; a Telugu speaker reviews before go-live)
  "i18n": {
    "te": {
      "greeting": "హాయ్ 📚 *{business}* కి స్వాగతం. మీ పరీక్ష కోసం ఉచిత 3-ప్రశ్నల క్విజ్ రాయండి, ప్రతి ఉదయం ఒక ప్రాక్టీస్ ప్రశ్న పొందండి.",
      "menu": [
        "ఈరోజు ఉచిత క్విజ్",
        "కోర్సులు, కిట్లు & ఫీజులు",
        "రోజువారీ ప్రశ్న ప్లాన్",
        "ఇది ఎలా పనిచేస్తుంది",
        "ఉచిత డెమో క్లాస్ / కౌన్సెలర్"
      ],
      "asks": {
        "service": "మీరు ఏ పరీక్షకు ప్రిపేర్ అవుతున్నారు?",
        "name": "బాగా చేశారు! మీ పేరు ఏమిటి? మీ స్కోర్ కార్డ్, రేపటి ప్రశ్న పంపుతాను."
      },
      "confirm": "🏆 *స్కోర్ కార్డ్ — {name}*\n📝 {service}: *{score}/3*\n\n{advice}\n\nకోర్సులు, ఫీజుల కోసం *2* అని, కౌన్సెలర్‌తో ఉచిత డెమో క్లాస్ కోసం *human* అని పంపండి.",
      "catalogTitle": "కోర్సులు, కిట్లు & ఫీజులు",
      "bookWord": "క్విజ్",
      "faqs": [
        "📅 ప్రతి ఉదయం 7:00 కి ఒక పరీక్ష స్థాయి ప్రశ్న వస్తుంది, సాయంత్రం జవాబు, 2 లైన్ల వివరణతో. ఎప్పటికీ ఉచితం. ఆపాలంటే ఎప్పుడైనా STOP అని పంపండి.",
        "ప్రతి కిట్‌లో సిలబస్ మ్యాప్, 300+ సాల్వ్ చేసిన ప్రశ్నలు, 5 మాక్ టెస్టులు, 30 రోజుల ప్లాన్ ఉంటాయి, అన్నీ WhatsApp లో PDF గా.",
        "7 రోజుల్లో నచ్చకపోతే పూర్తి రీఫండ్, ఏ ప్రశ్నలూ అడగం."
      ],
      "labels": {
        "₹18,000 (kit alone ₹199)": "₹18,000 (కిట్ మాత్రమే ₹199)",
        "₹12,000 (kit alone ₹149)": "₹12,000 (కిట్ మాత్రమే ₹149)",
        "₹6,500 (kit alone ₹149)": "₹6,500 (కిట్ మాత్రమే ₹149)",
        "₹15,000 (kit alone ₹199)": "₹15,000 (కిట్ మాత్రమే ₹199)",
        "TSPSC Group 2 — 4-month batch": "TSPSC Group 2 — 4 నెలల బ్యాచ్",
        "SSC CGL — weekend batch": "SSC CGL — వీకెండ్ బ్యాచ్",
        "RRB NTPC — online batch": "RRB NTPC — ఆన్‌లైన్ బ్యాచ్",
        "Bank PO — prelims + mains": "Bank PO — ప్రిలిమ్స్ + మెయిన్స్"
      }
    },
    "hi": {
      "greeting": "हाय 📚 *{business}* में स्वागत है. अपनी परीक्षा के लिए फ़्री 3-सवाल क्विज़ दें और हर सुबह एक प्रैक्टिस सवाल पाएँ.",
      "menu": [
        "आज का फ़्री क्विज़",
        "कोर्स, किट और फ़ीस",
        "रोज़ाना सवाल प्लान",
        "यह कैसे काम करता है",
        "फ़्री डेमो क्लास / काउंसलर"
      ],
      "asks": {
        "service": "आप किस परीक्षा की तैयारी कर रहे हैं?",
        "name": "बहुत बढ़िया! आपका नाम क्या है? मैं आपका स्कोर कार्ड और कल का सवाल भेजूँगा."
      },
      "confirm": "🏆 *स्कोर कार्ड — {name}*\n📝 {service}: *{score}/3*\n\n{advice}\n\nकोर्स और फ़ीस के लिए *2* भेजें, या काउंसलर के साथ फ़्री डेमो क्लास के लिए *human* भेजें.",
      "catalogTitle": "कोर्स, किट और फ़ीस",
      "bookWord": "क्विज़",
      "faqs": [
        "📅 हर सुबह 7:00 बजे एक परीक्षा-स्तर का सवाल आता है, और शाम को जवाब के साथ 2 लाइन की व्याख्या. हमेशा मुफ़्त. रोकने के लिए कभी भी STOP भेजें.",
        "हर किट में सिलेबस मैप, 300+ हल किए सवाल, 5 मॉक टेस्ट और 30 दिन का प्लान है, सब WhatsApp पर PDF में.",
        "7 दिन में पसंद न आए तो पूरा रिफ़ंड, कोई सवाल नहीं."
      ],
      "labels": {
        "₹18,000 (kit alone ₹199)": "₹18,000 (सिर्फ़ किट ₹199)",
        "₹12,000 (kit alone ₹149)": "₹12,000 (सिर्फ़ किट ₹149)",
        "₹6,500 (kit alone ₹149)": "₹6,500 (सिर्फ़ किट ₹149)",
        "₹15,000 (kit alone ₹199)": "₹15,000 (सिर्फ़ किट ₹199)",
        "TSPSC Group 2 — 4-month batch": "TSPSC Group 2 — 4 महीने का बैच",
        "SSC CGL — weekend batch": "SSC CGL — वीकेंड बैच",
        "RRB NTPC — online batch": "RRB NTPC — ऑनलाइन बैच",
        "Bank PO — prelims + mains": "Bank PO — प्रीलिम्स + मेन्स"
      }
    },
    "tg": {
      "greeting": "Hi 📚 *{business}* ki welcome. Mee exam kosam free 3-question quiz rayandi, prati morning oka practice question pondandi.",
      "menu": [
        "Ee roju free quiz",
        "Courses, kits & fees",
        "Daily question plan",
        "Idi ela work chestundi",
        "Free demo class / counsellor"
      ],
      "asks": {
        "service": "Meeru ye exam ki prepare avutunnaru?",
        "name": "Super! Mee peru enti? Mee score card, repati question pamputanu."
      },
      "confirm": "🏆 *Score card — {name}*\n📝 {service}: *{score}/3*\n\n{advice}\n\nCourses, fees kosam *2* ani, counsellor tho free demo class kosam *human* ani pampandi.",
      "catalogTitle": "Courses, kits & fees",
      "bookWord": "quiz",
      "faqs": [
        "📅 Prati morning 7:00 AM ki oka exam-level question vastundi, evening answer, 2-line explanation tho. Eppatiki free. Aapalante eppudaina STOP ani pampandi.",
        "Prati kit lo syllabus map, 300+ solved questions, 5 mock tests, 30-day plan untayi, anni WhatsApp lo PDF ga.",
        "7 rojullo nachakapothe full refund, questions adagam."
      ]
    },
    "hg": {
      "greeting": "Hi 📚 *{business}* mein swagat hai. Apne exam ke liye free 3-question quiz dijiye aur har subah ek practice question paiye.",
      "menu": [
        "Aaj ka free quiz",
        "Courses, kits aur fees",
        "Daily question plan",
        "Yeh kaise kaam karta hai",
        "Free demo class / counsellor"
      ],
      "asks": {
        "service": "Aap kis exam ki taiyari kar rahe hain?",
        "name": "Bahut badhiya! Aapka naam kya hai? Main aapka score card aur kal ka question bhejunga."
      },
      "confirm": "🏆 *Score card — {name}*\n📝 {service}: *{score}/3*\n\n{advice}\n\nCourses aur fees ke liye *2* bhejiye, ya counsellor ke saath free demo class ke liye *human* bhejiye.",
      "catalogTitle": "Courses, kits aur fees",
      "bookWord": "quiz",
      "faqs": [
        "📅 Har subah 7:00 AM par ek exam-level question aata hai, aur shaam ko answer ke saath 2-line explanation. Hamesha free. Rokne ke liye kabhi bhi STOP bhejiye.",
        "Har kit mein syllabus map, 300+ solved questions, 5 mock tests aur 30-day plan hai, sab WhatsApp par PDF mein.",
        "7 din mein pasand na aaye toh full refund, koi sawaal nahi."
      ]
    }
  }
};
