from qlib import *
S = 2   # Comprehension: 5 passages, 6 questions each; every answer is a line of the passage
PASS = []
def P(en, te): PASS.append({"en": en, "te": te}); return len(PASS) - 1
def C(p, en, te, opts, ee, et): Q(S, en, te, opts, ee, et, passage=p)
p = P("A village in Telangana had an old tank that had filled with silt over the years. Every summer the wells went dry, and women walked two kilometres to fetch water. One year the gram panchayat called a meeting. The villagers agreed to remove the silt themselves, and the farmers carried it to their fields as manure. The panchayat repaired the inlet channel with money from a government scheme. When the monsoon came, the tank filled to the brim for the first time in fifteen years. The water level in the wells rose, and farmers could grow a second crop. Now the villagers meet every year before the rains to clean the channel, because they have learned that a tank looked after by everyone lasts longer.",
      "తెలంగాణలోని ఒక గ్రామంలో పాత చెరువు ఏళ్లుగా పూడికతో నిండిపోయింది. ప్రతి వేసవిలో బావులు ఎండిపోయేవి; మహిళలు నీళ్ల కోసం రెండు కిలోమీటర్లు నడిచేవారు. ఒక ఏడాది గ్రామ పంచాయతీ సమావేశం ఏర్పాటు చేసింది. పూడికను తామే తీయడానికి గ్రామస్తులు అంగీకరించారు; రైతులు ఆ మట్టిని ఎరువుగా తమ పొలాలకు తీసుకెళ్లారు. ఒక ప్రభుత్వ పథకం నిధులతో పంచాయతీ నీటి సరఫరా కాలువను బాగు చేసింది. వర్షాకాలం రాగానే పదిహేనేళ్లలో మొదటిసారి చెరువు అంచుల వరకు నిండింది. బావుల్లో నీటి మట్టం పెరిగింది; రైతులు రెండో పంట వేయగలిగారు. అందరూ కలిసి చూసుకునే చెరువు ఎక్కువ కాలం నిలుస్తుందని నేర్చుకున్న గ్రామస్తులు ఇప్పుడు ప్రతి ఏడాది వర్షాలకు ముందు కలిసి కాలువను శుభ్రం చేస్తున్నారు.")
C(p, "Why did the women walk two kilometres?", "మహిళలు రెండు కిలోమీటర్లు ఎందుకు నడిచేవారు?",
  [("The wells went dry every summer", "ప్రతి వేసవిలో బావులు ఎండిపోయేవి"), ("The tank was too far from the village", "చెరువు గ్రామానికి చాలా దూరంలో ఉంది"), ("They worked in the fields", "వారు పొలాల్లో పనిచేసేవారు"), ("The panchayat asked them to", "పంచాయతీ అలా చెప్పింది")],
  "Line 2: every summer the wells went dry.", "రెండో వాక్యం: ప్రతి వేసవిలో బావులు ఎండిపోయేవి.")
C(p, "What did the farmers do with the silt?", "పూడిక మట్టిని రైతులు ఏం చేశారు?",
  [("Used it as manure in their fields", "ఎరువుగా తమ పొలాల్లో వాడారు"), ("Sold it to brick makers", "ఇటుకల తయారీదారులకు అమ్మారు"), ("Dumped it near the road", "రోడ్డు పక్కన పడేశారు"), ("Built the inlet channel with it", "దానితో కాలువ కట్టారు")],
  "The farmers carried the silt to their fields as manure.", "రైతులు ఆ మట్టిని ఎరువుగా తమ పొలాలకు తీసుకెళ్లారు.")
C(p, "How was the inlet channel repaired?", "నీటి సరఫరా కాలువను ఎలా బాగు చేశారు?",
  [("By the panchayat, with money from a government scheme", "ప్రభుత్వ పథకం నిధులతో పంచాయతీ"), ("By the farmers, with their own money", "రైతులు సొంత డబ్బుతో"), ("By a private company", "ఒక ప్రైవేట్ సంస్థ"), ("It was not repaired", "బాగు చేయలేదు")],
  "The panchayat repaired it with money from a government scheme.", "ప్రభుత్వ పథకం నిధులతో పంచాయతీ బాగు చేసింది.")
C(p, "What changed for the farmers after the tank filled?", "చెరువు నిండిన తర్వాత రైతులకు ఏం మారింది?",
  [("They could grow a second crop", "రెండో పంట వేయగలిగారు"), ("They stopped farming", "వ్యవసాయం మానేశారు"), ("They moved to the town", "పట్టణానికి వెళ్లిపోయారు"), ("They bought tractors", "ట్రాక్టర్లు కొన్నారు")],
  "The water level rose and farmers could grow a second crop.", "నీటి మట్టం పెరిగి రైతులు రెండో పంట వేయగలిగారు.")
C(p, "What is the main idea of the passage?", "ఈ ప్యాసేజీ ప్రధాన భావం ఏమిటి?",
  [("A shared resource lasts when everyone takes care of it", "అందరూ కలిసి చూసుకుంటే ఉమ్మడి వనరు నిలుస్తుంది"), ("Government schemes alone solve water problems", "ప్రభుత్వ పథకాలే నీటి సమస్యలను తీరుస్తాయి"), ("Silt is the best manure", "పూడిక మట్టే ఉత్తమ ఎరువు"), ("Women should not fetch water", "మహిళలు నీళ్లు తేకూడదు")],
  "The last line gives the lesson: a tank looked after by everyone lasts longer.", "చివరి వాక్యమే పాఠం: అందరూ కలిసి చూసుకునే చెరువు ఎక్కువ కాలం నిలుస్తుంది.")
C(p, "In the passage, \"filled to the brim\" means:", "ప్యాసేజీలో \"అంచుల వరకు నిండింది\" అంటే:",
  [("Completely full", "పూర్తిగా నిండింది"), ("Half full", "సగం నిండింది"), ("Overflowing and broken", "పొంగి తెగిపోయింది"), ("Slowly emptied", "నెమ్మదిగా ఖాళీ అయింది")],
  "The brim is the top edge; full to the top edge means completely full.", "అంచు అంటే పై అంచు; అంచుల వరకు అంటే పూర్తిగా నిండటం.")
p = P("Twelve women in a small town formed a self-help group. Each of them saved fifty rupees a month. After a year the bank, seeing their regular savings, gave the group a loan to buy six buffaloes. The women took turns to feed the animals and to carry the milk to the collection centre. Within three years they had repaid the loan and bought four more buffaloes. Some members used their income to send their daughters to college. The group's leader says that the money was important, but the greater change was that the women now speak with confidence at village meetings.",
      "ఒక చిన్న పట్టణంలోని పన్నెండు మంది మహిళలు స్వయం సహాయక సంఘంగా ఏర్పడ్డారు. ప్రతి ఒక్కరూ నెలకు యాభై రూపాయలు పొదుపు చేశారు. ఒక ఏడాది తర్వాత, వారి క్రమమైన పొదుపును చూసి బ్యాంకు ఆరు గేదెలు కొనడానికి సంఘానికి రుణం ఇచ్చింది. మహిళలు వంతుల వారీగా పశువులకు మేత వేశారు, పాలను సేకరణ కేంద్రానికి తీసుకెళ్లారు. మూడేళ్లలోనే వారు రుణం తీర్చి, మరో నాలుగు గేదెలు కొన్నారు. కొందరు సభ్యులు తమ ఆదాయంతో కూతుళ్లను కాలేజీకి పంపారు. డబ్బు ముఖ్యమే, కానీ మహిళలు ఇప్పుడు గ్రామ సమావేశాల్లో ధైర్యంగా మాట్లాడటమే అసలైన మార్పు అని సంఘ నాయకురాలు అంటారు.")
C(p, "How much did each member save every month?", "ప్రతి సభ్యురాలు నెలకు ఎంత పొదుపు చేశారు?", [("₹50", "₹50"), ("₹12", "₹12"), ("₹600", "₹600"), ("₹100", "₹100")],
  "Each of them saved fifty rupees a month.", "ప్రతి ఒక్కరూ నెలకు యాభై రూపాయలు పొదుపు చేశారు.")
C(p, "Why did the bank give the group a loan?", "బ్యాంకు సంఘానికి రుణం ఎందుకు ఇచ్చింది?",
  [("It saw their regular savings", "వారి క్రమమైన పొదుపును చూసి"), ("The panchayat asked it to", "పంచాయతీ కోరింది కాబట్టి"), ("They owned land", "వారికి భూమి ఉంది కాబట్టి"), ("They had a dairy already", "వారికి ఇప్పటికే డెయిరీ ఉంది కాబట్టి")],
  "The bank gave the loan after seeing their regular savings.", "క్రమమైన పొదుపును చూసి బ్యాంకు రుణం ఇచ్చింది.")
C(p, "How many buffaloes did the group have after three years?", "మూడేళ్ల తర్వాత సంఘం దగ్గర ఎన్ని గేదెలు ఉన్నాయి?", [10, 6, 4, 12],
  "Six bought with the loan and four more later: 6 + 4 = 10.", "రుణంతో ఆరు, తర్వాత మరో నాలుగు: 6 + 4 = 10.", )
C(p, "What did some members do with their income?", "కొందరు సభ్యులు తమ ఆదాయంతో ఏం చేశారు?",
  [("Sent their daughters to college", "కూతుళ్లను కాలేజీకి పంపారు"), ("Bought land", "భూమి కొన్నారు"), ("Opened a shop", "దుకాణం తెరిచారు"), ("Repaid other loans", "ఇతర రుణాలు తీర్చారు")],
  "Some members used their income to send their daughters to college.", "కొందరు సభ్యులు ఆదాయంతో కూతుళ్లను కాలేజీకి పంపారు.")
C(p, "According to the leader, what was the greater change?", "నాయకురాలి ప్రకారం అసలైన మార్పు ఏమిటి?",
  [("The women speak with confidence at village meetings", "మహిళలు గ్రామ సమావేశాల్లో ధైర్యంగా మాట్లాడటం"), ("The women earn more money", "మహిళలు ఎక్కువ డబ్బు సంపాదించడం"), ("The bank trusts them", "బ్యాంకు వారిని నమ్మడం"), ("They own more buffaloes", "వారి దగ్గర ఎక్కువ గేదెలు ఉండటం")],
  "The leader says the greater change was confidence at village meetings.", "గ్రామ సమావేశాల్లో ధైర్యమే అసలైన మార్పు అని నాయకురాలు అంటారు.")
C(p, "In the passage, \"repaid the loan\" means:", "ప్యాసేజీలో \"రుణం తీర్చి\" అంటే:",
  [("Paid the loan back", "రుణం తిరిగి చెల్లించి"), ("Took a new loan", "కొత్త రుణం తీసుకుని"), ("Forgot the loan", "రుణం మర్చిపోయి"), ("Asked for more time", "మరింత గడువు అడిగి")],
  "To repay is to pay back.", "తీర్చడం అంటే తిరిగి చెల్లించడం.")
p = P("Reading for twenty minutes a day can change a student's year. A student who reads this much spends more than a hundred hours a year with books. Reading widens vocabulary, because words met in a story are remembered better than words learnt from a list. It also trains attention, since a reader must hold an idea in mind until the end of a long sentence. The habit is easiest to build at a fixed time, such as just before sleep, and with books the reader enjoys. Teachers often say that the choice of book matters less than the daily habit.",
      "రోజుకు ఇరవై నిమిషాలు చదవడం ఒక విద్యార్థి సంవత్సరాన్నే మార్చగలదు. ఇంత చదివే విద్యార్థి ఏడాదిలో వంద గంటలకు పైగా పుస్తకాలతో గడుపుతాడు. చదవడం పదసంపదను పెంచుతుంది; ఎందుకంటే జాబితా నుంచి నేర్చుకున్న పదాల కంటే కథలో ఎదురైన పదాలు బాగా గుర్తుంటాయి. పొడవైన వాక్యం చివరి వరకు ఒక భావాన్ని మనసులో ఉంచుకోవాలి కాబట్టి చదవడం ఏకాగ్రతకు కూడా శిక్షణ ఇస్తుంది. నిద్రకు ముందు లాంటి ఒక నిర్ణీత సమయంలో, ఇష్టమైన పుస్తకాలతో ఈ అలవాటు సులభంగా ఏర్పడుతుంది. పుస్తకం ఎంపిక కంటే రోజువారీ అలవాటే ముఖ్యమని ఉపాధ్యాయులు తరచూ చెబుతారు.")
C(p, "How much time does a student who reads twenty minutes a day spend with books in a year?", "రోజుకు ఇరవై నిమిషాలు చదివే విద్యార్థి ఏడాదిలో పుస్తకాలతో ఎంత సమయం గడుపుతాడు?",
  [("More than a hundred hours", "వంద గంటలకు పైగా"), ("About twenty hours", "సుమారు ఇరవై గంటలు"), ("Less than fifty hours", "యాభై గంటల లోపు"), ("Exactly a thousand hours", "సరిగ్గా వెయ్యి గంటలు")],
  "The passage says more than a hundred hours (20 × 365 = 7,300 minutes, about 122 hours).", "ప్యాసేజీ వంద గంటలకు పైగా అంటుంది (20 × 365 = 7,300 నిమిషాలు, సుమారు 122 గంటలు).")
C(p, "According to the passage, which words are remembered better?", "ప్యాసేజీ ప్రకారం ఏ పదాలు బాగా గుర్తుంటాయి?",
  [("Words met in a story", "కథలో ఎదురైన పదాలు"), ("Words learnt from a list", "జాబితా నుంచి నేర్చుకున్న పదాలు"), ("Long words", "పొడవైన పదాలు"), ("Words a teacher writes on the board", "ఉపాధ్యాయుడు బోర్డుపై రాసిన పదాలు")],
  "Line 3 compares story words with words learnt from a list.", "మూడో వాక్యం కథలోని పదాలను జాబితా పదాలతో పోలుస్తుంది.")
C(p, "How does reading train attention?", "చదవడం ఏకాగ్రతకు ఎలా శిక్షణ ఇస్తుంది?",
  [("The reader must hold an idea in mind until a long sentence ends", "పొడవైన వాక్యం ముగిసేవరకు భావాన్ని మనసులో ఉంచుకోవాలి"), ("The reader reads aloud", "పైకి చదువుతారు"), ("The reader writes notes", "నోట్స్ రాస్తారు"), ("The reader reads fast", "వేగంగా చదువుతారు")],
  "Line 4 gives the reason.", "నాలుగో వాక్యం కారణం చెబుతుంది.")
C(p, "When is the habit easiest to build?", "ఈ అలవాటు ఎప్పుడు సులభంగా ఏర్పడుతుంది?",
  [("At a fixed time, with books the reader enjoys", "నిర్ణీత సమయంలో, ఇష్టమైన పుస్తకాలతో"), ("Only during holidays", "సెలవుల్లో మాత్రమే"), ("With the hardest books", "అత్యంత కష్టమైన పుస్తకాలతో"), ("At any time, with any book", "ఏ సమయంలోనైనా, ఏ పుస్తకంతోనైనా")],
  "Line 5: at a fixed time and with books the reader enjoys.", "ఐదో వాక్యం: నిర్ణీత సమయంలో, ఇష్టమైన పుస్తకాలతో.")
C(p, "According to teachers, what matters more than the choice of book?", "ఉపాధ్యాయుల ప్రకారం పుస్తకం ఎంపిక కంటే ఏది ముఖ్యం?",
  [("The daily habit", "రోజువారీ అలవాటు"), ("The price of the book", "పుస్తకం ధర"), ("The size of the book", "పుస్తకం పరిమాణం"), ("The language of the book", "పుస్తకం భాష")],
  "The last line says so.", "చివరి వాక్యం అదే చెబుతుంది.")
C(p, "Which is the best title for the passage?", "ఈ ప్యాసేజీకి ఉత్తమ శీర్షిక ఏది?",
  [("The power of a daily reading habit", "రోజువారీ పఠన అలవాటు శక్తి"), ("How to choose a book", "పుస్తకాన్ని ఎలా ఎంచుకోవాలి"), ("Words in a list", "జాబితాలో పదాలు"), ("Sleep and students", "నిద్ర, విద్యార్థులు")],
  "Every line is about what a daily reading habit does.", "ప్రతి వాక్యం రోజువారీ పఠనం గురించే.")
p = P("When the weather office issues a cyclone warning, the first hours matter most. Fishermen are told not to go to sea, and boats already out are called back. People living in low-lying areas near the coast are moved to cyclone shelters, which are built on raised ground with strong walls. Officials check that the shelters have drinking water, food and medicines. After the storm passes, teams first clear the roads so that relief can reach the villages. Experience has shown that early warning and quick evacuation save far more lives than relief work after the disaster.",
      "వాతావరణ శాఖ తుఫాను హెచ్చరిక జారీ చేసినప్పుడు మొదటి గంటలే అత్యంత ముఖ్యమైనవి. మత్స్యకారులను సముద్రంలోకి వెళ్లవద్దని చెబుతారు; ఇప్పటికే బయట ఉన్న పడవలను వెనక్కి పిలుస్తారు. తీరానికి దగ్గరగా లోతట్టు ప్రాంతాల్లో నివసించేవారిని తుఫాను ఆశ్రయ కేంద్రాలకు తరలిస్తారు; ఇవి బలమైన గోడలతో ఎత్తైన ప్రదేశాల్లో నిర్మించినవి. ఆశ్రయ కేంద్రాల్లో తాగునీరు, ఆహారం, మందులు ఉన్నాయో లేదో అధికారులు చూస్తారు. తుఫాను దాటిన తర్వాత, సహాయం గ్రామాలకు చేరేలా బృందాలు మొదట రోడ్లను శుభ్రం చేస్తాయి. విపత్తు తర్వాతి సహాయక చర్యల కంటే ముందస్తు హెచ్చరిక, వేగవంతమైన తరలింపు ఎన్నో ఎక్కువ ప్రాణాలను కాపాడతాయని అనుభవం చెబుతోంది.")
C(p, "What are fishermen told when a cyclone warning is issued?", "తుఫాను హెచ్చరిక వచ్చినప్పుడు మత్స్యకారులకు ఏం చెబుతారు?",
  [("Not to go to sea", "సముద్రంలోకి వెళ్లవద్దని"), ("To go further out to sea", "సముద్రంలో ఇంకా దూరం వెళ్లమని"), ("To sell their boats", "పడవలు అమ్మేయమని"), ("To move to the hills", "కొండలకు వెళ్లమని")],
  "Line 2: fishermen are told not to go to sea.", "రెండో వాక్యం: సముద్రంలోకి వెళ్లవద్దని చెబుతారు.")
C(p, "Where are cyclone shelters built?", "తుఫాను ఆశ్రయ కేంద్రాలను ఎక్కడ నిర్మిస్తారు?",
  [("On raised ground, with strong walls", "బలమైన గోడలతో ఎత్తైన ప్రదేశాల్లో"), ("On the beach", "సముద్ర తీరంపై"), ("In low-lying areas", "లోతట్టు ప్రాంతాల్లో"), ("Inside the town hall", "టౌన్ హాల్ లోపల")],
  "Line 3 describes the shelters.", "మూడో వాక్యం ఆశ్రయ కేంద్రాలను వర్ణిస్తుంది.")
C(p, "What do officials check in the shelters?", "ఆశ్రయ కేంద్రాల్లో అధికారులు ఏం చూస్తారు?",
  [("Drinking water, food and medicines", "తాగునీరు, ఆహారం, మందులు"), ("Only the number of rooms", "గదుల సంఖ్య మాత్రమే"), ("The boats of fishermen", "మత్స్యకారుల పడవలు"), ("The weather office reports", "వాతావరణ శాఖ నివేదికలు")],
  "Line 4 lists them.", "నాలుగో వాక్యం వాటిని పేర్కొంటుంది.")
C(p, "What is done first after the storm passes?", "తుఫాను దాటిన తర్వాత మొదట ఏం చేస్తారు?",
  [("Roads are cleared so relief can reach the villages", "సహాయం చేరేలా రోడ్లను శుభ్రం చేస్తారు"), ("Houses are rebuilt", "ఇళ్లను తిరిగి కడతారు"), ("Fishermen go back to sea", "మత్స్యకారులు సముద్రంలోకి వెళ్తారు"), ("Shelters are closed", "ఆశ్రయ కేంద్రాలను మూసేస్తారు")],
  "Line 5: teams first clear the roads.", "ఐదో వాక్యం: బృందాలు మొదట రోడ్లను శుభ్రం చేస్తాయి.")
C(p, "According to the passage, what saves the most lives?", "ప్యాసేజీ ప్రకారం ఏది ఎక్కువ ప్రాణాలను కాపాడుతుంది?",
  [("Early warning and quick evacuation", "ముందస్తు హెచ్చరిక, వేగవంతమైన తరలింపు"), ("Relief work after the disaster", "విపత్తు తర్వాతి సహాయక చర్యలు"), ("Strong boats", "బలమైన పడవలు"), ("Clearing roads", "రోడ్లు శుభ్రం చేయడం")],
  "The last line says so.", "చివరి వాక్యం అదే చెబుతుంది.")
C(p, "In the passage, \"evacuation\" means:", "ప్యాసేజీలో \"తరలింపు\" అంటే:",
  [("Moving people away from danger", "ప్రజలను ప్రమాదం నుంచి దూరంగా తీసుకెళ్లడం"), ("Giving people food", "ప్రజలకు ఆహారం ఇవ్వడం"), ("Warning people by radio", "రేడియో ద్వారా హెచ్చరించడం"), ("Building shelters", "ఆశ్రయాలు నిర్మించడం")],
  "People are moved from low-lying areas to shelters: that is evacuation.", "లోతట్టు ప్రాంతాల నుంచి ఆశ్రయాలకు ప్రజలను తీసుకెళ్లడమే తరలింపు.")
p = P("A vegetable seller in a town market once took only cash. Customers often had no change, and she lost sales. Her son helped her put up a QR code linked to her bank account. Now customers scan the code and pay the exact amount. At the end of the day she checks the payments on her phone. She still keeps some cash, because a few older customers prefer it. She has also learned never to share her PIN or a one-time password, even with someone who says he is calling from the bank.",
      "ఒక పట్టణ మార్కెట్‌లోని కూరగాయల వ్యాపారి ఒకప్పుడు నగదు మాత్రమే తీసుకునేది. చాలాసార్లు కొనుగోలుదారుల దగ్గర చిల్లర ఉండేది కాదు; ఆమె అమ్మకాలు కోల్పోయేది. ఆమె కొడుకు ఆమె బ్యాంకు ఖాతాకు అనుసంధానమైన QR కోడ్ పెట్టడానికి సహాయం చేశాడు. ఇప్పుడు కొనుగోలుదారులు కోడ్ స్కాన్ చేసి సరిగ్గా ఉన్న మొత్తం చెల్లిస్తున్నారు. రోజు చివర ఆమె తన ఫోన్‌లో చెల్లింపులను చూసుకుంటుంది. కొందరు వృద్ధ కొనుగోలుదారులు నగదునే ఇష్టపడతారు కాబట్టి ఆమె ఇప్పటికీ కొంత నగదు ఉంచుకుంటుంది. బ్యాంకు నుంచి ఫోన్ చేస్తున్నానని ఎవరైనా చెప్పినా తన PIN గానీ, వన్-టైమ్ పాస్‌వర్డ్ గానీ ఎప్పుడూ చెప్పకూడదని కూడా ఆమె నేర్చుకుంది.")
C(p, "Why did the seller lose sales when she took only cash?", "నగదు మాత్రమే తీసుకున్నప్పుడు వ్యాపారి అమ్మకాలు ఎందుకు కోల్పోయింది?",
  [("Customers often had no change", "కొనుగోలుదారుల దగ్గర తరచూ చిల్లర ఉండేది కాదు"), ("Her prices were high", "ఆమె ధరలు ఎక్కువ"), ("Her vegetables were old", "ఆమె కూరగాయలు పాతవి"), ("The market closed early", "మార్కెట్ త్వరగా మూసేవారు")],
  "Line 2 gives the reason.", "రెండో వాక్యం కారణం చెబుతుంది.")
C(p, "Who helped her put up the QR code?", "QR కోడ్ పెట్టడానికి ఆమెకు ఎవరు సహాయం చేశారు?", [("Her son", "ఆమె కొడుకు"), ("A bank officer", "బ్యాంకు అధికారి"), ("A customer", "ఒక కొనుగోలుదారు"), ("Her neighbour", "ఆమె పొరుగువారు")],
  "Line 3: her son helped her.", "మూడో వాక్యం: ఆమె కొడుకు సహాయం చేశాడు.")
C(p, "How does she check the payments?", "ఆమె చెల్లింపులను ఎలా చూసుకుంటుంది?",
  [("On her phone at the end of the day", "రోజు చివర తన ఫోన్‌లో"), ("At the bank every week", "ప్రతి వారం బ్యాంకులో"), ("In a notebook", "ఒక నోట్‌బుక్‌లో"), ("She does not check them", "చూసుకోదు")],
  "Line 5 says so.", "ఐదో వాక్యం అదే చెబుతుంది.")
C(p, "Why does she still keep some cash?", "ఆమె ఇప్పటికీ కొంత నగదు ఎందుకు ఉంచుకుంటుంది?",
  [("A few older customers prefer cash", "కొందరు వృద్ధ కొనుగోలుదారులు నగదునే ఇష్టపడతారు"), ("The QR code often fails", "QR కోడ్ తరచూ పనిచేయదు"), ("The bank asked her to", "బ్యాంకు అలా చెప్పింది"), ("She does not trust her phone", "ఆమెకు ఫోన్‌పై నమ్మకం లేదు")],
  "Line 6 gives the reason.", "ఆరో వాక్యం కారణం చెబుతుంది.")
C(p, "What has she learned never to share?", "ఏవి ఎప్పుడూ చెప్పకూడదని ఆమె నేర్చుకుంది?",
  [("Her PIN or a one-time password", "తన PIN, వన్-టైమ్ పాస్‌వర్డ్"), ("Her shop's address", "తన దుకాణం చిరునామా"), ("Her QR code", "తన QR కోడ్"), ("Her vegetable prices", "తన కూరగాయల ధరలు")],
  "The last line says so.", "చివరి వాక్యం అదే చెబుతుంది.")
C(p, "What is the main point of the passage?", "ఈ ప్యాసేజీ ముఖ్య ఉద్దేశం ఏమిటి?",
  [("Digital payments help a small seller when used carefully", "జాగ్రత్తగా వాడితే డిజిటల్ చెల్లింపులు చిన్న వ్యాపారికి సహాయపడతాయి"), ("Cash should be banned", "నగదును నిషేధించాలి"), ("Older customers dislike markets", "వృద్ధులకు మార్కెట్లు ఇష్టం ఉండవు"), ("Banks call sellers every day", "బ్యాంకులు రోజూ వ్యాపారులకు ఫోన్ చేస్తాయి")],
  "It shows the gain (exact payments) and the care needed (never share a PIN or OTP).", "లాభాన్ని (సరైన చెల్లింపు), జాగ్రత్తను (PIN, OTP చెప్పకూడదు) రెండింటినీ చూపుతుంది.")
