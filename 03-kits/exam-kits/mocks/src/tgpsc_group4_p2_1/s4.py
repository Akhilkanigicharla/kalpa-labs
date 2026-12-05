from qlib import *
import random, itertools
S = 3   # Re-arrangement of sentences: four sentences, put them in the right order
R = [
(["Ravi woke up early on the day of his exam.", "He revised his notes once more after breakfast.", "Then he reached the centre half an hour before time.", "As a result, he wrote the paper without any hurry."],
 ["పరీక్ష రోజు రవి త్వరగా నిద్ర లేచాడు.", "అల్పాహారం తర్వాత అతను నోట్స్‌ను మరోసారి చదువుకున్నాడు.", "తర్వాత అతను సమయానికి అరగంట ముందే కేంద్రానికి చేరుకున్నాడు.", "దాంతో అతను ఎలాంటి తొందర లేకుండా పరీక్ష రాశాడు."]),
(["A seed needs water, air and warmth to grow.", "When it gets these, it begins to swell.", "Soon a small root comes out of it.", "Later a shoot rises above the soil."],
 ["విత్తనం మొలకెత్తడానికి నీరు, గాలి, వెచ్చదనం కావాలి.", "అవి అందినప్పుడు అది ఉబ్బడం మొదలవుతుంది.", "కొద్ది రోజుల్లో దాని నుంచి చిన్న వేరు బయటకు వస్తుంది.", "తర్వాత ఒక మొలక నేల పైకి వస్తుంది."]),
(["The panchayat decided to build a new school.", "First, it chose a plot near the bus stop.", "Then the villagers raised part of the money.", "The school opened its doors the next June."],
 ["కొత్త పాఠశాల కట్టాలని పంచాయతీ నిర్ణయించింది.", "ముందుగా బస్టాప్ దగ్గర ఒక స్థలాన్ని ఎంచుకుంది.", "తర్వాత గ్రామస్తులు కొంత డబ్బు సేకరించారు.", "మరుసటి జూన్‌లో పాఠశాల ప్రారంభమైంది."]),
(["Plastic bags are cheap and easy to carry.", "However, they do not rot away for a very long time.", "They block drains and harm the cattle that eat them.", "That is why many towns have banned thin plastic bags."],
 ["ప్లాస్టిక్ సంచులు చౌకగా, తీసుకెళ్లడానికి సులువుగా ఉంటాయి.", "అయితే అవి చాలా కాలం వరకు కుళ్లిపోవు.", "అవి మురుగు కాలువలను మూసేస్తాయి; వాటిని తినే పశువులకు హాని చేస్తాయి.", "అందుకే చాలా పట్టణాలు పలుచని ప్లాస్టిక్ సంచులను నిషేధించాయి."]),
(["Sita wanted to open a savings account.", "She went to the nearest bank with her documents.", "The officer helped her fill in the form.", "Within a week she received her passbook."],
 ["సీత పొదుపు ఖాతా తెరవాలనుకుంది.", "ఆమె తన పత్రాలతో దగ్గరలోని బ్యాంకుకు వెళ్లింది.", "అధికారి ఆమెకు దరఖాస్తు నింపడంలో సహాయం చేశారు.", "వారం రోజుల్లో ఆమెకు పాస్‌బుక్ అందింది."]),
(["Water boils at 100 °C at sea level.", "On a high mountain, the air pressure is lower.", "So water there boils at a lower temperature.", "This is why food takes longer to cook in the hills."],
 ["సముద్ర మట్టం వద్ద నీరు 100 °C వద్ద మరుగుతుంది.", "ఎత్తైన పర్వతంపై గాలి పీడనం తక్కువగా ఉంటుంది.", "కాబట్టి అక్కడ నీరు తక్కువ ఉష్ణోగ్రత వద్దే మరుగుతుంది.", "అందుకే కొండ ప్రాంతాల్లో వంట ఉడకడానికి ఎక్కువ సమయం పడుతుంది."]),
(["The farmer had the soil of his field tested.", "The report showed that it lacked nitrogen.", "He added the right amount of fertiliser.", "His crop that year was much better."],
 ["రైతు తన పొలం మట్టిని పరీక్ష చేయించాడు.", "దానిలో నత్రజని తక్కువగా ఉందని నివేదిక చూపింది.", "అతను సరైన మోతాదులో ఎరువు వేశాడు.", "ఆ ఏడాది అతని పంట చాలా బాగా వచ్చింది."]),
(["Our class planned a trip to Warangal.", "We visited the Thousand Pillar Temple in the morning.", "After lunch we walked around the fort.", "In the evening we returned home, tired but happy."],
 ["మా తరగతి వరంగల్ విహారయాత్రకు ప్లాన్ చేసింది.", "ఉదయం మేం వేయి స్తంభాల గుడిని చూశాం.", "భోజనం తర్వాత కోట చుట్టూ నడిచాం.", "సాయంత్రం అలసిపోయినా సంతోషంగా ఇంటికి తిరిగి వచ్చాం."]),
(["Washing hands is a simple habit.", "Yet it stops many diseases from spreading.", "Doctors advise washing them with soap for twenty seconds.", "This should be done before meals and after using the toilet."],
 ["చేతులు కడుక్కోవడం ఒక సులభమైన అలవాటు.", "అయినా అది చాలా వ్యాధులు వ్యాపించకుండా ఆపుతుంది.", "సబ్బుతో ఇరవై సెకన్ల పాటు కడుక్కోవాలని వైద్యులు సూచిస్తారు.", "భోజనానికి ముందు, మరుగుదొడ్డి వాడిన తర్వాత ఇలా చేయాలి."]),
(["The bus broke down halfway to the city.", "The driver called the depot for help.", "An hour later a second bus arrived.", "The passengers reached the city by noon."],
 ["నగరానికి వెళ్లే దారిలో సగంలో బస్సు చెడిపోయింది.", "డ్రైవర్ సహాయం కోసం డిపోకు ఫోన్ చేశాడు.", "గంట తర్వాత మరో బస్సు వచ్చింది.", "మధ్యాహ్నానికి ప్రయాణికులు నగరానికి చేరుకున్నారు."]),
(["Rain was scarce in the district this year.", "By March the wells had begun to dry up.", "The government sent water tankers to the villages.", "It also began work on a new pipeline."],
 ["ఈ ఏడాది జిల్లాలో వర్షాలు తక్కువగా కురిశాయి.", "మార్చి నాటికి బావులు ఎండిపోవడం మొదలైంది.", "ప్రభుత్వం గ్రామాలకు నీటి ట్యాంకర్లు పంపింది.", "కొత్త పైప్‌లైన్ పనిని కూడా ప్రారంభించింది."]),
(["Mobile phones have made banking easier.", "People can now send money in seconds.", "But fraudsters also use phones to cheat people.", "So one must never share an OTP with anyone."],
 ["మొబైల్ ఫోన్లు బ్యాంకింగ్‌ను సులభం చేశాయి.", "ప్రజలు ఇప్పుడు క్షణాల్లో డబ్బు పంపగలుగుతున్నారు.", "కానీ మోసగాళ్లు కూడా ప్రజలను మోసం చేయడానికి ఫోన్లు వాడుతున్నారు.", "కాబట్టి OTP ని ఎవరికీ ఎప్పుడూ చెప్పకూడదు."]),
(["Kumar started a small tailoring shop.", "At first he had very few customers.", "Slowly his neat work became known in the area.", "Today he employs three other tailors."],
 ["కుమార్ ఒక చిన్న దర్జీ దుకాణం ప్రారంభించాడు.", "మొదట్లో అతనికి చాలా తక్కువ మంది కస్టమర్లు ఉండేవారు.", "నెమ్మదిగా అతని చక్కని పని ఆ ప్రాంతంలో పేరు తెచ్చుకుంది.", "ఈ రోజు అతని దగ్గర మరో ముగ్గురు దర్జీలు పనిచేస్తున్నారు."]),
(["A good letter begins with a clear subject.", "The first paragraph states the purpose.", "The next paragraph gives the details.", "It ends with a polite request and the signature."],
 ["మంచి లేఖ స్పష్టమైన విషయంతో మొదలవుతుంది.", "మొదటి పేరా ఉద్దేశాన్ని చెబుతుంది.", "తర్వాతి పేరా వివరాలు ఇస్తుంది.", "మర్యాదపూర్వక అభ్యర్థన, సంతకంతో లేఖ ముగుస్తుంది."]),
(["The library bought fifty new books.", "The librarian displayed them near the entrance.", "Many students borrowed them in the first week.", "So the library ordered fifty more."],
 ["గ్రంథాలయం యాభై కొత్త పుస్తకాలు కొన్నది.", "గ్రంథపాలకుడు వాటిని ప్రవేశ ద్వారం దగ్గర ప్రదర్శించాడు.", "మొదటి వారంలోనే చాలా మంది విద్యార్థులు వాటిని తీసుకెళ్లారు.", "దాంతో గ్రంథాలయం మరో యాభై పుస్తకాలకు ఆర్డర్ ఇచ్చింది."]),
(["Trees take in carbon dioxide.", "In daylight they give out oxygen.", "They also give shade and hold the soil together.", "Therefore planting trees helps both people and the land."],
 ["చెట్లు కార్బన్ డయాక్సైడ్‌ను గ్రహిస్తాయి.", "పగటి వెలుగులో అవి ఆక్సిజన్‌ను విడుదల చేస్తాయి.", "అవి నీడనిస్తాయి, నేలను పట్టి ఉంచుతాయి.", "అందువల్ల చెట్లు నాటడం ప్రజలకూ, నేలకూ మేలు చేస్తుంది."]),
(["The festival was only a week away.", "The women of the street began to collect flowers.", "On the festival day they arranged them in tall stacks.", "In the evening they sang and danced around the stacks."],
 ["పండుగకు ఇంకా వారం రోజులే ఉంది.", "వీధిలోని మహిళలు పూలు సేకరించడం మొదలుపెట్టారు.", "పండుగ రోజు వారు వాటిని ఎత్తైన దొంతరలుగా పేర్చారు.", "సాయంత్రం ఆ దొంతరల చుట్టూ పాటలు పాడుతూ ఆడారు."]),
(["The meeting was fixed for ten o'clock.", "Most members came on time.", "The secretary read out the report of the last meeting.", "Then the members discussed the new proposal."],
 ["సమావేశం పది గంటలకు నిర్ణయించారు.", "చాలా మంది సభ్యులు సమయానికి వచ్చారు.", "కార్యదర్శి గత సమావేశ నివేదికను చదివి వినిపించారు.", "తర్వాత సభ్యులు కొత్త ప్రతిపాదనపై చర్చించారు."]),
(["Lakshmi wanted to learn to use a computer.", "She joined a free course at the community centre.", "After three months she could type letters and send e-mail.", "Now she works in the office of a local trader."],
 ["లక్ష్మి కంప్యూటర్ వాడటం నేర్చుకోవాలనుకుంది.", "ఆమె సామాజిక కేంద్రంలో ఉచిత కోర్సులో చేరింది.", "మూడు నెలల తర్వాత ఆమె లేఖలు టైప్ చేయగలిగింది, ఈ-మెయిల్ పంపగలిగింది.", "ఇప్పుడు ఆమె ఒక స్థానిక వ్యాపారి కార్యాలయంలో పనిచేస్తోంది."]),
(["The river rose suddenly after a heavy downpour.", "Officials sounded an alarm in the low-lying areas.", "People moved to the school building on the hill.", "No one was hurt when the water entered the houses."],
 ["భారీ వర్షం తర్వాత నది ఒక్కసారిగా పెరిగింది.", "అధికారులు లోతట్టు ప్రాంతాల్లో హెచ్చరిక మోగించారు.", "ప్రజలు కొండపై ఉన్న పాఠశాల భవనానికి వెళ్లారు.", "నీరు ఇళ్లలోకి వచ్చినప్పుడు ఎవరికీ గాయాలు కాలేదు."]),
(["A candle needs air to burn.", "If a glass is placed over it, the air inside gets used up.", "The flame then grows weak.", "Finally it goes out."],
 ["కొవ్వొత్తి వెలగడానికి గాలి కావాలి.", "దానిపై ఒక గ్లాసు బోర్లిస్తే లోపలి గాలి అయిపోతుంది.", "అప్పుడు మంట బలహీనపడుతుంది.", "చివరకు అది ఆరిపోతుంది."]),
(["The shopkeeper counted the cash at the end of the day.", "He found that it was 200 rupees short.", "He checked his sales book carefully.", "He saw that he had given a customer the wrong change."],
 ["దుకాణదారు రోజు చివర నగదు లెక్కించాడు.", "అందులో 200 రూపాయలు తక్కువగా ఉన్నాయని గమనించాడు.", "అతను తన అమ్మకాల పుస్తకాన్ని జాగ్రత్తగా పరిశీలించాడు.", "ఒక కస్టమర్‌కు తప్పు చిల్లర ఇచ్చినట్లు అతనికి తెలిసింది."]),
(["The new road was opened last year.", "It joined the village to the main highway.", "Farmers can now take their produce to the market quickly.", "As a result, they get better prices."],
 ["కొత్త రోడ్డును గత ఏడాది ప్రారంభించారు.", "అది గ్రామాన్ని ప్రధాన రహదారితో కలిపింది.", "రైతులు ఇప్పుడు తమ పంటను త్వరగా మార్కెట్‌కు తీసుకెళ్లగలుగుతున్నారు.", "దాంతో వారికి మంచి ధరలు లభిస్తున్నాయి."]),
(["Exercise keeps the body fit.", "It also helps us sleep well.", "Doctors suggest walking for at least thirty minutes a day.", "Even a short walk is better than none."],
 ["వ్యాయామం శరీరాన్ని దృఢంగా ఉంచుతుంది.", "అది బాగా నిద్రపట్టడానికీ సహాయపడుతుంది.", "రోజుకు కనీసం ముప్పై నిమిషాలు నడవాలని వైద్యులు సూచిస్తారు.", "అసలు నడవకపోవడం కంటే కొద్దిసేపు నడిచినా మేలే."]),
(["The teacher gave the class a difficult problem.", "Nobody could solve it at first.", "Then Ramesh suggested drawing a diagram.", "With the diagram, the answer became clear."],
 ["ఉపాధ్యాయుడు తరగతికి ఒక కష్టమైన లెక్క ఇచ్చారు.", "మొదట ఎవరూ దాన్ని చేయలేకపోయారు.", "అప్పుడు రమేష్ ఒక చిత్రం గీయమని సూచించాడు.", "ఆ చిత్రంతో జవాబు స్పష్టమైంది."]),
(["A fire broke out in the market at night.", "A watchman saw the smoke and called the fire service.", "The fire engines arrived within fifteen minutes.", "Because of the quick call, only two shops were damaged."],
 ["రాత్రి మార్కెట్‌లో అగ్ని ప్రమాదం జరిగింది.", "ఒక కాపలాదారు పొగను చూసి అగ్నిమాపక శాఖకు ఫోన్ చేశాడు.", "పదిహేను నిమిషాల్లోనే ఫైర్ ఇంజన్లు వచ్చాయి.", "వెంటనే ఫోన్ చేయడం వల్ల రెండు దుకాణాలు మాత్రమే దెబ్బతిన్నాయి."]),
(["Honey bees live in large colonies.", "The queen bee lays the eggs.", "Worker bees collect nectar and build the comb.", "Together they make honey for the whole hive."],
 ["తేనెటీగలు పెద్ద సమూహాలుగా జీవిస్తాయి.", "రాణి ఈగ గుడ్లు పెడుతుంది.", "కూలి ఈగలు మకరందాన్ని సేకరించి, తేనెపట్టును నిర్మిస్తాయి.", "అన్నీ కలిసి మొత్తం తేనెపట్టు కోసం తేనెను తయారు చేస్తాయి."]),
(["Sunil saved part of his salary every month.", "After two years he had enough for a down payment.", "He took a small loan for the rest.", "He then bought a motorcycle for his work."],
 ["సునీల్ ప్రతి నెలా జీతంలో కొంత పొదుపు చేశాడు.", "రెండేళ్ల తర్వాత ముందస్తు చెల్లింపుకు సరిపడా డబ్బు కూడింది.", "మిగతా మొత్తానికి చిన్న రుణం తీసుకున్నాడు.", "తర్వాత తన పని కోసం ఒక మోటార్‌సైకిల్ కొన్నాడు."]),
(["The government announced a new scholarship.", "Students had to apply online before the last date.", "Many students in villages did not know how to apply.", "So the school teachers helped them fill in the forms."],
 ["ప్రభుత్వం కొత్త ఉపకార వేతనాన్ని ప్రకటించింది.", "విద్యార్థులు చివరి తేదీలోగా ఆన్‌లైన్‌లో దరఖాస్తు చేయాలి.", "గ్రామాల్లోని చాలా మంది విద్యార్థులకు ఎలా దరఖాస్తు చేయాలో తెలియదు.", "కాబట్టి పాఠశాల ఉపాధ్యాయులు దరఖాస్తులు నింపడంలో వారికి సహాయం చేశారు."]),
(["Light travels much faster than sound.", "In a storm, lightning and thunder happen at the same moment.", "But we see the flash first.", "We hear the thunder a few seconds later."],
 ["కాంతి ధ్వని కంటే చాలా వేగంగా ప్రయాణిస్తుంది.", "తుఫానులో మెరుపు, ఉరుము ఒకే క్షణంలో సంభవిస్తాయి.", "కానీ మనకు మెరుపు ముందు కనిపిస్తుంది.", "ఉరుము కొన్ని సెకన్ల తర్వాత వినిపిస్తుంది."]),
]
assert len(R) == 30
rnd = random.Random(4)
for en, te in R:
    assert len(en) == len(te) == 4
    perm = list(range(4)); rnd.shuffle(perm)            # perm[k] = which sentence sits under label k
    while perm == [0, 1, 2, 3]: rnd.shuffle(perm)
    lab = "PQRS"; at = {perm[k]: lab[k] for k in range(4)}
    right = "".join(at[i] for i in range(4))
    wrong = set()
    while len(wrong) < 3:
        w = "".join(rnd.sample(lab, 4))
        if w != right: wrong.add(w)
    shown_en = " ".join(f"{lab[k]}. {en[perm[k]]}" for k in range(4)); shown_te = " ".join(f"{lab[k]}. {te[perm[k]]}" for k in range(4))
    Q(S, "Arrange the sentences in the right order.", "వాక్యాలను సరైన క్రమంలో అమర్చండి.", [right] + sorted(wrong),
      "In order: " + " ".join(en), "సరైన క్రమం: " + " ".join(te))
    QS[-1]["l"] = {"en": [f"{lab[k]}. {en[perm[k]]}" for k in range(4)], "te": [f"{lab[k]}. {te[perm[k]]}" for k in range(4)]}
