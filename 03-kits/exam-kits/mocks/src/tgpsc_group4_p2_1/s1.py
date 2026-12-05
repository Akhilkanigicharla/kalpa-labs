from qlib import *
S = 0   # Mental ability (verbal and non-verbal)
nx = "What comes next in the series?"; nxt = "శ్రేణిలో తర్వాత వచ్చేది ఏది?"
# number series
s = [3, 7, 15, 31, 63]; Q(S, f"{nx} {', '.join(map(str, s))}, ?", f"{nxt} {', '.join(map(str, s))}, ?", [127, 125, 126, 129],
  "Each term is double the previous one plus 1: 63 × 2 + 1 = 127.", "ప్రతి పదం = ముందు పదం × 2 + 1: 63 × 2 + 1 = 127.", check=63*2+1)
s = [2, 6, 12, 20, 30]; Q(S, f"{nx} {', '.join(map(str, s))}, ?", f"{nxt} {', '.join(map(str, s))}, ?", [42, 40, 36, 44],
  "The terms are 1×2, 2×3, 3×4, 4×5, 5×6, so next is 6×7 = 42.", "పదాలు 1×2, 2×3, 3×4, 4×5, 5×6; తర్వాతిది 6×7 = 42.", check=6*7)
s = [4, 9, 25, 49, 121]; Q(S, f"{nx} {', '.join(map(str, s))}, ?", f"{nxt} {', '.join(map(str, s))}, ?", [169, 144, 196, 225],
  "Squares of the prime numbers 2, 3, 5, 7, 11; the next prime is 13 and 13² = 169.", "ప్రధాన సంఖ్యలు 2, 3, 5, 7, 11 ల వర్గాలు; తర్వాతి ప్రధాన సంఖ్య 13, 13² = 169.", check=13**2)
s = [7, 10, 16, 25, 37]; Q(S, f"{nx} {', '.join(map(str, s))}, ?", f"{nxt} {', '.join(map(str, s))}, ?", [52, 49, 50, 55],
  "Differences are 3, 6, 9, 12, so the next difference is 15: 37 + 15 = 52.", "తేడాలు 3, 6, 9, 12; తర్వాతి తేడా 15: 37 + 15 = 52.", check=37+15)
w = [2, 5, 10, 17, 26, 38, 50]; good = [n*n+1 for n in range(1, 8)]
Q(S, f"Find the wrong number in the series: {', '.join(map(str, w))}", f"శ్రేణిలో తప్పు సంఖ్యను కనుక్కోండి: {', '.join(map(str, w))}", [38, 26, 50, 17],
  "The terms are n² + 1: 2, 5, 10, 17, 26, 37, 50. So 38 should be 37.", "పదాలు n² + 1: 2, 5, 10, 17, 26, 37, 50. కాబట్టి 38 స్థానంలో 37 ఉండాలి.", check=[a for a, b in zip(w, good) if a != b][0])
# letter series
L = lambda n: chr(64 + n)
Q(S, f"{nx} A, C, F, J, O, ?", f"{nxt} A, C, F, J, O, ?", ["U", "T", "V", "S"],
  "Letter positions 1, 3, 6, 10, 15 grow by 2, 3, 4, 5; next is 15 + 6 = 21 = U.", "అక్షర స్థానాలు 1, 3, 6, 10, 15 (తేడాలు 2, 3, 4, 5); తర్వాతిది 15 + 6 = 21 = U.", check=L(21))
Q(S, f"{nx} AZ, BY, CX, DW, ?", f"{nxt} AZ, BY, CX, DW, ?", ["EV", "EU", "FV", "EW"],
  "The first letter moves forward (A, B, C, D, E) and the second moves back (Z, Y, X, W, V).", "మొదటి అక్షరం ముందుకు (A, B, C, D, E), రెండోది వెనక్కి (Z, Y, X, W, V) కదులుతుంది.", check=L(5)+L(22))
Q(S, f"{nx} BDF, HJL, NPR, ?", f"{nxt} BDF, HJL, NPR, ?", ["TVX", "TUV", "SUW", "UWY"],
  "Every letter is 2 places after the one before it: B D F H J L N P R T V X.", "ప్రతి అక్షరం ముందుదానికి 2 స్థానాల తర్వాత: B D F H J L N P R T V X.", check=L(20)+L(22)+L(24))
# analogy
Q(S, "3 : 27 :: 5 : ?", "3 : 27 :: 5 : ?", [125, 25, 15, 225], "27 = 3³, so the answer is 5³ = 125.", "27 = 3³; కాబట్టి జవాబు 5³ = 125.", check=5**3)
Q(S, "ACE : BDF :: GIK : ?", "ACE : BDF :: GIK : ?", ["HJL", "HIJ", "IKM", "GHI"], "Each letter moves one place forward: G→H, I→J, K→L.", "ప్రతి అక్షరం ఒక స్థానం ముందుకు: G→H, I→J, K→L.", check="HJL")
Q(S, "Doctor : Hospital :: Teacher : ?", "డాక్టర్ : ఆసుపత్రి :: ఉపాధ్యాయుడు : ?", [("School", "పాఠశాల"), ("Student", "విద్యార్థి"), ("Book", "పుస్తకం"), ("Lesson", "పాఠం")],
  "A doctor works in a hospital; a teacher works in a school.", "డాక్టర్ ఆసుపత్రిలో పనిచేస్తారు; ఉపాధ్యాయుడు పాఠశాలలో పనిచేస్తారు.")
# odd one out
ns = [17, 23, 29, 35, 41]; isp = lambda n: n > 1 and all(n % d for d in range(2, int(n**.5)+1))
Q(S, f"Find the odd one out: {', '.join(map(str, ns))}", f"భిన్నమైనదాన్ని గుర్తించండి: {', '.join(map(str, ns))}", [35, 23, 29, 41],
  "All are prime except 35 = 5 × 7.", "35 = 5 × 7 తప్ప మిగతావన్నీ ప్రధాన సంఖ్యలు.", check=[n for n in ns if not isp(n)][0])
Q(S, "Find the odd one out: Apple, Mango, Potato, Banana", "భిన్నమైనదాన్ని గుర్తించండి: ఆపిల్, మామిడి, బంగాళదుంప, అరటి", [("Potato", "బంగాళదుంప"), ("Apple", "ఆపిల్"), ("Mango", "మామిడి"), ("Banana", "అరటి")],
  "Potato is a vegetable that grows under the ground; the others are fruits.", "బంగాళదుంప భూమి లోపల పెరిగే కూరగాయ; మిగతావి పండ్లు.")
ns = [121, 144, 169, 190, 196]
Q(S, f"Find the odd one out: {', '.join(map(str, ns))}", f"భిన్నమైనదాన్ని గుర్తించండి: {', '.join(map(str, ns))}", [190, 121, 169, 196],
  "121, 144, 169 and 196 are squares of 11, 12, 13 and 14; 190 is not a perfect square.", "121, 144, 169, 196 లు 11, 12, 13, 14 ల వర్గాలు; 190 పరిపూర్ణ వర్గం కాదు.", check=[n for n in ns if int(n**.5)**2 != n][0])
# coding
enc = lambda w, k: "".join(chr((ord(c) - 65 + k) % 26 + 65) for c in w)
Q(S, "If CAT is written as DBU, how is DOG written in that code?", "ఒక కోడ్‌లో CAT ను DBU అని రాస్తే, DOG ను ఎలా రాస్తారు?", ["EPH", "EOH", "CNF", "EPG"],
  "Each letter moves one place forward: D→E, O→P, G→H.", "ప్రతి అక్షరం ఒక స్థానం ముందుకు: D→E, O→P, G→H.", check=enc("DOG", 1))
Q(S, "If SCHOOL is written as TDIPPM, how is CLASS written in that code?", "SCHOOL ను TDIPPM అని రాస్తే, CLASS ను ఎలా రాస్తారు?", ["DMBTT", "DMBST", "BKZRR", "DLBTT"],
  "Each letter moves one place forward: C→D, L→M, A→B, S→T, S→T.", "ప్రతి అక్షరం ఒక స్థానం ముందుకు: C→D, L→M, A→B, S→T, S→T.", check=enc("CLASS", 1))
Q(S, "If MANGO is written as OCPIQ, how is APPLE written in that code?", "MANGO ను OCPIQ అని రాస్తే, APPLE ను ఎలా రాస్తారు?", ["CRRNG", "BQQMF", "CRRMG", "CQRNG"],
  "Each letter moves two places forward: A→C, P→R, P→R, L→N, E→G.", "ప్రతి అక్షరం రెండు స్థానాలు ముందుకు: A→C, P→R, P→R, L→N, E→G.", check=enc("APPLE", 2))
v = sum(ord(c) - 64 for c in "TELANGANA")
Q(S, "If A = 1, B = 2, … Z = 26, what is the sum of the letters of TELANGANA?", "A = 1, B = 2, … Z = 26 అయితే TELANGANA లోని అక్షరాల విలువల మొత్తం ఎంత?", [75, 73, 77, 80],
  "T20 + E5 + L12 + A1 + N14 + G7 + A1 + N14 + A1 = 75.", "T20 + E5 + L12 + A1 + N14 + G7 + A1 + N14 + A1 = 75.", check=v)
# blood relations
Q(S, "Pointing to a boy, Ravi said, \"He is the son of my father's only son.\" How is the boy related to Ravi?", "ఒక అబ్బాయిని చూపిస్తూ రవి ఇలా అన్నాడు: \"ఇతను మా నాన్నకు ఉన్న ఒక్కగానొక్క కొడుకు కొడుకు.\" ఆ అబ్బాయి రవికి ఏమవుతాడు?",
  [("Son", "కొడుకు"), ("Brother", "సోదరుడు"), ("Nephew", "మేనల్లుడు"), ("Cousin", "కజిన్ (వరుసకు సోదరుడు)")],
  "Ravi's father's only son is Ravi himself, so the boy is Ravi's son.", "రవి తండ్రికి ఉన్న ఒక్కగానొక్క కొడుకు రవే; కాబట్టి ఆ అబ్బాయి రవి కొడుకు.")
Q(S, "A is B's sister. C is B's mother. D is C's father. How is A related to D?", "A, B కి సోదరి. C, B కి తల్లి. D, C కి తండ్రి. A, D కి ఏమవుతుంది?",
  [("Granddaughter", "మనవరాలు"), ("Daughter", "కూతురు"), ("Grandmother", "అమ్మమ్మ"), ("Niece", "మేనకోడలు")],
  "A is C's daughter, and D is C's father, so A is D's granddaughter.", "A, C కి కూతురు; D, C కి తండ్రి; కాబట్టి A, D కి మనవరాలు.")
Q(S, "P is the brother of Q. Q is the daughter of R. S is R's husband. How is P related to S?", "P, Q కి సోదరుడు. Q, R కి కూతురు. S, R భర్త. P, S కి ఏమవుతాడు?",
  [("Son", "కొడుకు"), ("Brother", "సోదరుడు"), ("Father", "తండ్రి"), ("Nephew", "మేనల్లుడు")],
  "P and Q are children of R; S is R's husband, so P is S's son.", "P, Q లు R పిల్లలు; S, R భర్త; కాబట్టి P, S కి కొడుకు.")
# directions (checked with coordinates)
x, y = 0, 0; y += 5; x += 3; y -= 5
Q(S, "Raju walks 5 km north, turns right and walks 3 km, then turns right again and walks 5 km. How far is he from the start, and in which direction?",
  "రాజు ఉత్తరం వైపు 5 కి.మీ. నడిచి, కుడికి తిరిగి 3 కి.మీ. నడిచి, మళ్లీ కుడికి తిరిగి 5 కి.మీ. నడిచాడు. మొదలైన చోటు నుంచి అతను ఎంత దూరంలో, ఏ దిశలో ఉన్నాడు?",
  [("3 km east", "తూర్పున 3 కి.మీ."), ("3 km west", "పడమరన 3 కి.మీ."), ("5 km east", "తూర్పున 5 కి.మీ."), ("13 km north", "ఉత్తరాన 13 కి.మీ.")],
  "North 5, east 3, south 5: he ends 3 km east of the start.", "ఉత్తరం 5, తూర్పు 3, దక్షిణం 5: చివరకు మొదలు నుంచి తూర్పున 3 కి.మీ.", check=f"{x} km east" if (x, y) == (3, 0) else None)
Q(S, "A man walks 6 km east and then 8 km north. What is the shortest distance from his starting point?", "ఒక వ్యక్తి తూర్పుకు 6 కి.మీ., తర్వాత ఉత్తరానికి 8 కి.మీ. నడిచాడు. మొదలైన చోటు నుంచి కనిష్ఠ దూరం ఎంత?",
  [("10 km", "10 కి.మీ."), ("14 km", "14 కి.మీ."), ("12 km", "12 కి.మీ."), ("2 km", "2 కి.మీ.")],
  "√(6² + 8²) = √100 = 10 km.", "√(6² + 8²) = √100 = 10 కి.మీ.", check=f"{int(math.hypot(6, 8))} km")
a = (0 + 90 - 135) % 360; names = {0: "north", 45: "north-east", 90: "east", 135: "south-east", 180: "south", 225: "south-west", 270: "west", 315: "north-west"}
Q(S, "Sita faces north. She turns 90° clockwise and then 135° anticlockwise. Which direction does she face now?", "సీత ఉత్తరం వైపు చూస్తోంది. ఆమె సవ్యదిశలో 90°, తర్వాత అపసవ్యదిశలో 135° తిరిగింది. ఇప్పుడు ఏ దిశ వైపు చూస్తోంది?",
  [("North-west", "వాయవ్యం"), ("North-east", "ఈశాన్యం"), ("South-west", "నైరుతి"), ("West", "పడమర")],
  "90° clockwise makes her face east; 135° anticlockwise from east is north-west.", "సవ్యదిశలో 90° తిరిగితే తూర్పు; తూర్పు నుంచి అపసవ్యదిశలో 135° అంటే వాయవ్యం.", check=names[a].capitalize())
# ranking
Q(S, "Ravi is 12th from the top and 18th from the bottom in his class. How many students are in the class?", "రవి తరగతిలో పై నుంచి 12వ, కింద నుంచి 18వ స్థానంలో ఉన్నాడు. తరగతిలో ఎంత మంది విద్యార్థులు ఉన్నారు?",
  [29, 30, 28, 31], "12 + 18 − 1 = 29 (Ravi is counted twice).", "12 + 18 − 1 = 29 (రవిని రెండుసార్లు లెక్కించాం).", check=12+18-1)
Q(S, "In a row of 40 students, Sita is 15th from the left. What is her position from the right?", "40 మంది విద్యార్థుల వరుసలో సీత ఎడమ నుంచి 15వ స్థానంలో ఉంది. కుడి నుంచి ఆమె స్థానం ఎంత?",
  [26, 25, 27, 24], "40 − 15 + 1 = 26.", "40 − 15 + 1 = 26.", check=40-15+1)
# clocks and calendar
ang = abs(30*3 - 5.5*40); ang = min(ang, 360 - ang)
Q(S, "What is the angle between the hour hand and the minute hand of a clock at 3:40?", "3:40 సమయంలో గడియారంలోని గంటల ముల్లు, నిమిషాల ముల్లు మధ్య కోణం ఎంత?",
  ["130°", "120°", "140°", "150°"], "Angle = |30 × 3 − 5.5 × 40| = |90 − 220| = 130°.", "కోణం = |30 × 3 − 5.5 × 40| = |90 − 220| = 130°.", check=f"{int(ang)}°")
d = datetime.date(2026, 1, 1).strftime("%A"); assert datetime.date(2025, 1, 1).strftime("%A") == "Wednesday"
TE = {"Thursday": "గురువారం", "Friday": "శుక్రవారం", "Tuesday": "మంగళవారం", "Wednesday": "బుధవారం"}
Q(S, "1 January 2025 was a Wednesday. What day of the week was 1 January 2026?", "2025 జనవరి 1 బుధవారం. 2026 జనవరి 1 ఏ వారం?",
  [(k, TE[k]) for k in ("Thursday", "Friday", "Tuesday", "Wednesday")], "2025 is not a leap year: 365 days = 52 weeks + 1 day, so one day later: Thursday.",
  "2025 లీపు సంవత్సరం కాదు: 365 రోజులు = 52 వారాలు + 1 రోజు; కాబట్టి ఒక రోజు తర్వాత: గురువారం.", check=d)
h, m = 4, 20; mh, mm = (11 - h, 60 - m) if m else (12 - h, 0)
Q(S, "A clock shows 4:20. What time does its mirror image show?", "ఒక గడియారం 4:20 చూపుతోంది. దాని అద్దం ప్రతిబింబం ఏ సమయం చూపుతుంది?", ["7:40", "8:40", "7:20", "8:20"],
  "Mirror time = 11:60 − 4:20 = 7:40.", "అద్దం సమయం = 11:60 − 4:20 = 7:40.", check=f"{mh}:{mm}")
gs = ["ABC", "DEF", "GHJ", "KLM"]; cons = lambda g: all(ord(b) - ord(a) == 1 for a, b in zip(g, g[1:]))
Q(S, "Find the odd one out: ABC, DEF, GHJ, KLM", "భిన్నమైనదాన్ని గుర్తించండి: ABC, DEF, GHJ, KLM", ["GHJ", "ABC", "DEF", "KLM"],
  "The others are three letters in a row; GHJ skips I.", "మిగతావి వరుసగా ఉన్న మూడు అక్షరాలు; GHJ లో I లేదు.", check=[g for g in gs if not cons(g)][0])
