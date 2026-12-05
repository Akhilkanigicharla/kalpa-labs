from qlib import *
import itertools
S = 1   # Logical reasoning
O = {"one": ("Only I follows", "I మాత్రమే అనుసరిస్తుంది"), "two": ("Only II follows", "II మాత్రమే అనుసరిస్తుంది"),
     "both": ("Both I and II follow", "I, II రెండూ అనుసరిస్తాయి"), "neither": ("Neither I nor II follows", "I గానీ II గానీ అనుసరించవు"),
     "either": ("Either I or II follows", "I లేదా II లో ఏదో ఒకటి అనుసరిస్తుంది")}
def SY(st_en, st_te, c_en, c_te, prem, c1, c2, why_en, why_te, opts=("one", "two", "both", "neither")):
    r = syl(prem, c1, c2); order = [r] + [k for k in opts if k != r][:3]
    if r not in opts: order = [r] + list(opts)[:3]
    Q(S, f"Statements: {st_en} Conclusions: I. {c_en[0]} II. {c_en[1]}", f"ప్రకటనలు: {st_te} నిర్ధారణలు: I. {c_te[0]} II. {c_te[1]}",
      [O[k] for k in order], why_en, why_te)
SY("All pens are books. All books are bags.", "అన్ని పెన్నులు పుస్తకాలు. అన్ని పుస్తకాలు సంచులు.", ("All pens are bags.", "Some bags are pens."), ("అన్ని పెన్నులు సంచులు.", "కొన్ని సంచులు పెన్నులు."),
   [("all", "pen", "book"), ("all", "book", "bag")], ("all", "pen", "bag"), ("some", "bag", "pen"),
   "Pens sit inside books and books inside bags, so all pens are bags, and those pens are some of the bags.", "పెన్నులు పుస్తకాల లోపల, పుస్తకాలు సంచుల లోపల; కాబట్టి అన్ని పెన్నులు సంచులు; ఆ పెన్నులే కొన్ని సంచులు.")
SY("Some cats are dogs. No dog is a rat.", "కొన్ని పిల్లులు కుక్కలు. ఏ కుక్కా ఎలుక కాదు.", ("Some cats are not rats.", "No cat is a rat."), ("కొన్ని పిల్లులు ఎలుకలు కావు.", "ఏ పిల్లీ ఎలుక కాదు."),
   [("some", "cat", "dog"), ("no", "dog", "rat")], ("somenot", "cat", "rat"), ("no", "cat", "rat"),
   "The cats that are dogs cannot be rats, so some cats are not rats. Other cats may still be rats, so II does not follow.", "కుక్కలైన పిల్లులు ఎలుకలు కావు; కాబట్టి కొన్ని పిల్లులు ఎలుకలు కావు. మిగతా పిల్లులు ఎలుకలు కావచ్చు; కాబట్టి II అనుసరించదు.")
SY("No tree is a flower. All flowers are leaves.", "ఏ చెట్టూ పువ్వు కాదు. అన్ని పువ్వులు ఆకులు.", ("No leaf is a tree.", "Some leaves are not trees."), ("ఏ ఆకూ చెట్టు కాదు.", "కొన్ని ఆకులు చెట్లు కావు."),
   [("no", "tree", "flower"), ("all", "flower", "leaf")], ("no", "leaf", "tree"), ("somenot", "leaf", "tree"),
   "The leaves that are flowers are not trees, so some leaves are not trees. Other leaves may be trees, so I does not follow.", "పువ్వులైన ఆకులు చెట్లు కావు; కాబట్టి కొన్ని ఆకులు చెట్లు కావు. మిగతా ఆకులు చెట్లు కావచ్చు; కాబట్టి I అనుసరించదు.")
SY("All students are boys. No boy is tall.", "అందరు విద్యార్థులు అబ్బాయిలు. ఏ అబ్బాయీ పొడవు కాదు.", ("No student is tall.", "Some boys are students."), ("ఏ విద్యార్థీ పొడవు కాదు.", "కొందరు అబ్బాయిలు విద్యార్థులు."),
   [("all", "student", "boy"), ("no", "boy", "tall")], ("no", "student", "tall"), ("some", "boy", "student"),
   "Students are inside boys and no boy is tall, so no student is tall; and the students are some of the boys.", "విద్యార్థులు అబ్బాయిల లోపల ఉన్నారు, ఏ అబ్బాయీ పొడవు కాదు; కాబట్టి ఏ విద్యార్థీ పొడవు కాదు; విద్యార్థులే కొందరు అబ్బాయిలు.")
SY("Some chairs are tables. Some tables are doors.", "కొన్ని కుర్చీలు బల్లలు. కొన్ని బల్లలు తలుపులు.", ("Some chairs are doors.", "No door is a chair."), ("కొన్ని కుర్చీలు తలుపులు.", "ఏ తలుపూ కుర్చీ కాదు."),
   [("some", "chair", "table"), ("some", "table", "door")], ("some", "chair", "door"), ("no", "door", "chair"),
   "Neither is certain on its own, but one of them must be true: either some chairs are doors, or none are.", "ఏదీ ఒంటరిగా ఖచ్చితం కాదు; కానీ రెండింటిలో ఒకటి తప్పక నిజం: కొన్ని కుర్చీలు తలుపులు, లేదా ఏవీ కావు.",
   opts=("either", "one", "two", "neither"))
SY("All roses are red. Some red things are cars.", "అన్ని గులాబీలు ఎర్రవి. కొన్ని ఎర్రని వస్తువులు కార్లు.", ("Some roses are cars.", "Some cars are red."), ("కొన్ని గులాబీలు కార్లు.", "కొన్ని కార్లు ఎర్రవి."),
   [("all", "rose", "red"), ("some", "red", "car")], ("some", "rose", "car"), ("some", "car", "red"),
   "Some red things are cars, so some cars are red. The red cars need not be roses, so I does not follow.", "కొన్ని ఎర్రని వస్తువులు కార్లు; కాబట్టి కొన్ని కార్లు ఎర్రవి. ఎర్రని కార్లు గులాబీలు కానక్కర్లేదు; కాబట్టి I అనుసరించదు.")
SY("No pen is a pencil. No pencil is an eraser.", "ఏ పెన్నూ పెన్సిల్ కాదు. ఏ పెన్సిలూ రబ్బరు కాదు.", ("No pen is an eraser.", "Some erasers are pens."), ("ఏ పెన్నూ రబ్బరు కాదు.", "కొన్ని రబ్బర్లు పెన్నులు."),
   [("no", "pen", "pencil"), ("no", "pencil", "eraser")], ("no", "pen", "eraser"), ("some", "eraser", "pen"),
   "Two 'no' statements say nothing about pens and erasers, but one of the two must be true: either some erasers are pens, or none are.", "రెండు 'కాదు' ప్రకటనలు పెన్నులు, రబ్బర్ల గురించి ఏమీ చెప్పవు; కానీ ఒకటి తప్పక నిజం: కొన్ని రబ్బర్లు పెన్నులు, లేదా ఏవీ కావు.",
   opts=("either", "one", "two", "both"))
SY("All farmers are workers. Some workers are singers.", "అందరు రైతులు శ్రామికులు. కొందరు శ్రామికులు గాయకులు.", ("Some farmers are singers.", "All singers are workers."), ("కొందరు రైతులు గాయకులు.", "అందరు గాయకులు శ్రామికులు."),
   [("all", "farmer", "worker"), ("some", "worker", "singer")], ("some", "farmer", "singer"), ("all", "singer", "worker"),
   "The singing workers need not be farmers, and only some singers are known to be workers, so neither follows.", "పాడే శ్రామికులు రైతులు కానక్కర్లేదు; కొందరు గాయకులే శ్రామికులని తెలుసు; కాబట్టి ఏదీ అనుసరించదు.")
# statements (standard judgement questions)
Q(S, "Statement: \"Use our toothpaste for whiter teeth,\" says an advertisement. Assumptions: I. People want whiter teeth. II. People notice advertisements.",
  "ప్రకటన: \"తెల్లని పళ్ల కోసం మా టూత్‌పేస్ట్ వాడండి\" అని ఒక వాణిజ్య ప్రకటన చెబుతోంది. ఊహలు: I. ప్రజలు తెల్లని పళ్లు కోరుకుంటారు. II. ప్రజలు వాణిజ్య ప్రకటనలను గమనిస్తారు.",
  [("Both I and II are implicit", "I, II రెండూ అంతర్లీనం"), ("Only I is implicit", "I మాత్రమే అంతర్లీనం"), ("Only II is implicit", "II మాత్రమే అంతర్లీనం"), ("Neither is implicit", "ఏదీ అంతర్లీనం కాదు")],
  "The company advertises because it believes people want whiter teeth and that they will see the advertisement.", "ప్రజలు తెల్లని పళ్లు కోరుకుంటారని, ప్రకటనను చూస్తారని నమ్మే సంస్థ ప్రకటన ఇస్తుంది.")
Q(S, "Statement: \"Children should be given food rich in proteins.\" Assumptions: I. Proteins help children grow. II. Children do not like proteins.",
  "ప్రకటన: \"పిల్లలకు మాంసకృత్తులు (ప్రొటీన్లు) ఎక్కువగా ఉన్న ఆహారం ఇవ్వాలి.\" ఊహలు: I. ప్రొటీన్లు పిల్లల ఎదుగుదలకు సహాయపడతాయి. II. పిల్లలకు ప్రొటీన్లు ఇష్టం ఉండదు.",
  [("Only I is implicit", "I మాత్రమే అంతర్లీనం"), ("Only II is implicit", "II మాత్రమే అంతర్లీనం"), ("Both I and II are implicit", "I, II రెండూ అంతర్లీనం"), ("Neither is implicit", "ఏదీ అంతర్లీనం కాదు")],
  "The advice makes sense only if proteins help children grow. Nothing in it is about what children like.", "ప్రొటీన్లు ఎదుగుదలకు సహాయపడితేనే ఈ సలహాకు అర్థం ఉంటుంది. పిల్లల ఇష్టాల గురించి ఇందులో ఏమీ లేదు.")
Q(S, "Statement: Many students failed in mathematics in the board exam. Courses of action: I. Mathematics teachers should get training in better teaching methods. II. Every student who failed should be stopped from further study.",
  "ప్రకటన: బోర్డు పరీక్షలో చాలా మంది విద్యార్థులు గణితంలో ఫెయిలయ్యారు. చర్యలు: I. గణిత ఉపాధ్యాయులకు మెరుగైన బోధనా పద్ధతుల్లో శిక్షణ ఇవ్వాలి. II. ఫెయిలైన ప్రతి విద్యార్థినీ తదుపరి చదువు నుంచి ఆపేయాలి.",
  [("Only I follows", "I మాత్రమే అనుసరించదగినది"), ("Only II follows", "II మాత్రమే అనుసరించదగినది"), ("Both I and II follow", "I, II రెండూ అనుసరించదగినవి"), ("Neither follows", "ఏదీ అనుసరించదగినది కాదు")],
  "Training teachers deals with the cause. Stopping students' studies is harsh and does not solve the problem.", "ఉపాధ్యాయ శిక్షణ కారణాన్ని పరిష్కరిస్తుంది. విద్యార్థుల చదువును ఆపడం కఠినమైనది; సమస్యను పరిష్కరించదు.")
Q(S, "Statements: I. The river overflowed after heavy rain in the hills. II. Many villages near the river were flooded.",
  "ప్రకటనలు: I. కొండల్లో భారీ వర్షం తర్వాత నది పొంగిపొర్లింది. II. నది దగ్గరి చాలా గ్రామాలు వరదలో మునిగాయి.",
  [("I is the cause and II is its effect", "I కారణం, II దాని ఫలితం"), ("II is the cause and I is its effect", "II కారణం, I దాని ఫలితం"), ("Both are effects of separate causes", "రెండూ వేర్వేరు కారణాల ఫలితాలు"), ("Both are independent causes", "రెండూ స్వతంత్ర కారణాలు")],
  "The river overflowing is what flooded the villages.", "నది పొంగడం వల్లే గ్రామాలు మునిగాయి.")
Q(S, "Statement: \"Only those who have a valid ticket will be allowed into the stadium.\" Conclusions: I. Some people may not be allowed into the stadium. II. Tickets are costly.",
  "ప్రకటన: \"చెల్లుబాటయ్యే టికెట్ ఉన్నవారిని మాత్రమే స్టేడియంలోకి అనుమతిస్తారు.\" నిర్ధారణలు: I. కొందరిని స్టేడియంలోకి అనుమతించకపోవచ్చు. II. టికెట్లు ఖరీదైనవి.",
  [O["one"], O["two"], O["both"], O["neither"]],
  "Those without a ticket will not be allowed in, so I follows. The statement says nothing about price.", "టికెట్ లేనివారిని అనుమతించరు; కాబట్టి I అనుసరిస్తుంది. ధర గురించి ప్రకటనలో ఏమీ లేదు.")
# linear seating, checked by trying every order
P6 = "PQRSTU"
def lin():
    out = []
    for o in itertools.permutations(P6):
        pos = {c: i for i, c in enumerate(o)}
        if pos["P"] not in (0, 5): continue
        if pos["R"] != pos["P"] + 2: continue
        if abs(pos["S"] - pos["R"]) != 1: continue
        if abs(pos["T"] - pos["P"]) == 1: continue
        if pos["T"] not in (0, 5): continue
        if pos["U"] != pos["Q"] + 1: continue
        out.append(o)
    return out
sol = lin(); assert len(sol) == 1, sol; o = sol[0]
SEAT = ("Six friends P, Q, R, S, T and U sit in a row facing north. P sits at one end. R sits second to the right of P. S sits next to R. T does not sit next to P but sits at an end. U sits immediately to the right of Q.",
        "P, Q, R, S, T, U అనే ఆరుగురు స్నేహితులు ఉత్తరం వైపు చూస్తూ ఒకే వరుసలో కూర్చున్నారు. P ఒక చివర కూర్చున్నాడు. R, P కి కుడివైపు రెండో స్థానంలో ఉన్నాడు. S, R పక్కన కూర్చున్నాడు. T, P పక్కన కూర్చోలేదు, కానీ ఒక చివర కూర్చున్నాడు. U, Q కి వెంటనే కుడివైపు ఉన్నాడు.")
order = " ".join(o)
Q(S, SEAT[0] + " Who sits at the right end?", SEAT[1] + " కుడి చివర ఎవరు కూర్చున్నారు?", [o[5]] + [c for c in "TSQU" if c != o[5]][:3],
  f"The only order that fits every clue, left to right: {order}.", f"అన్ని సూచనలకు సరిపోయే ఒకే ఒక క్రమం, ఎడమ నుంచి కుడికి: {order}.", check=o[5])
Q(S, SEAT[0] + " Who sits between P and R?", SEAT[1] + " P, R ల మధ్య ఎవరు కూర్చున్నారు?", [o[1]] + [c for c in "QSTU" if c != o[1]][:3],
  f"Left to right: {order}.", f"ఎడమ నుంచి కుడికి: {order}.", check=o[o.index("P") + 1])
nb = abs(o.index("P") - o.index("T")) - 1
Q(S, SEAT[0] + " How many people sit between P and T?", SEAT[1] + " P, T ల మధ్య ఎంత మంది కూర్చున్నారు?", [nb] + [x for x in (1, 2, 3, 4) if x != nb][:3],
  f"Left to right: {order}.", f"ఎడమ నుంచి కుడికి: {order}.", check=nb)
# circular seating (6 seats, facing the centre; seat k+1 is to the left of seat k when facing the centre: clockwise order)
def circ():
    out = []
    for rest in itertools.permutations("BCDEF"):
        o = ("A",) + rest; pos = {c: i for i, c in enumerate(o)}
        left = lambda c: o[(pos[c] + 1) % 6]; right = lambda c: o[(pos[c] - 1) % 6]
        if o[(pos["A"] + 3) % 6] != "D": continue            # D sits opposite A
        if left("A") != "B": continue                       # B sits to the immediate left of A
        if right("D") != "C": continue                      # C sits to the immediate right of D
        if right("A") != "F": continue                      # F sits to the immediate right of A
        out.append(o)
    return out
sol = circ(); assert len(sol) == 1, sol; co = sol[0]; pc = {c: i for i, c in enumerate(co)}
CIR = ("Six people A, B, C, D, E and F sit around a round table, facing the centre. D sits opposite A. B sits to the immediate left of A. C sits to the immediate right of D. F sits to the immediate right of A.",
       "A, B, C, D, E, F అనే ఆరుగురు గుండ్రని బల్ల చుట్టూ మధ్య వైపు చూస్తూ కూర్చున్నారు. D, A కి ఎదురుగా ఉన్నాడు. B, A కి వెంటనే ఎడమవైపు ఉన్నాడు. C, D కి వెంటనే కుడివైపు ఉన్నాడు. F, A కి వెంటనే కుడివైపు ఉన్నాడు.")
ring = " → ".join(co)
opp_e = co[(pc["E"] + 3) % 6]
Q(S, CIR[0] + " Who sits opposite E?", CIR[1] + " E కి ఎదురుగా ఎవరు కూర్చున్నారు?", [opp_e] + [c for c in "BCDF" if c != opp_e][:3],
  f"Going to the left (clockwise) from A: {ring}.", f"A నుంచి ఎడమవైపు (సవ్యదిశ) వెళ్తే: {ring}.", check=opp_e)
lf = co[(pc["F"] + 1) % 6]
Q(S, CIR[0] + " Who sits to the immediate left of F?", CIR[1] + " F కి వెంటనే ఎడమవైపు ఎవరు కూర్చున్నారు?", [lf] + [c for c in "ABCE" if c != lf][:3],
  f"Going to the left from A: {ring}.", f"A నుంచి ఎడమవైపు వెళ్తే: {ring}.", check=lf)
nbE = sorted([co[(pc["E"] + 1) % 6], co[(pc["E"] - 1) % 6]]); ansE = f"{nbE[0]} and {nbE[1]}"
Q(S, CIR[0] + " Who are the two neighbours of E?", CIR[1] + " E కి ఇరువైపులా ఎవరు కూర్చున్నారు?",
  [(ansE, f"{nbE[0]}, {nbE[1]}")] + [(f"{a} and {b}", f"{a}, {b}") for a, b in (("B", "D"), ("A", "C"), ("B", "F"), ("C", "F")) if sorted([a, b]) != nbE][:3],
  f"Going to the left from A: {ring}.", f"A నుంచి ఎడమవైపు వెళ్తే: {ring}.", check=ansE)
# ordering puzzle
hs = [o for o in itertools.permutations("ABCDE") if o.index("B") < o.index("D") and o.index("A") < o.index("B") and o[-1] == "C" and o.index("E") < o.index("A")]
assert len(hs) == 1; ho = hs[0]   # tallest first
HT = ("Five friends A, B, C, D and E differ in height. B is taller than D but shorter than A. C is the shortest. E is taller than A.",
      "A, B, C, D, E అనే ఐదుగురు స్నేహితుల ఎత్తులు వేర్వేరు. B, D కంటే పొడవు, A కంటే పొట్టి. C అందరికంటే పొట్టి. E, A కంటే పొడవు.")
hs_ = " > ".join(ho)
Q(S, HT[0] + " Who is the tallest?", HT[1] + " అందరికంటే పొడవు ఎవరు?", [ho[0], "A", "B", "D"], f"Tallest to shortest: {hs_}.", f"పొడవు నుంచి పొట్టి వరకు: {hs_}.", check=ho[0])
Q(S, HT[0] + " Who is in the middle?", HT[1] + " మధ్యలో ఎవరు ఉన్నారు?", [ho[2], "A", "D", "E"], f"Tallest to shortest: {hs_}.", f"పొడవు నుంచి పొట్టి వరకు: {hs_}.", check=ho[2])
Q(S, HT[0] + " Who is the second shortest?", HT[1] + " పొట్టివారిలో రెండో వారు ఎవరు?", [ho[3], "B", "A", "C"], f"Tallest to shortest: {hs_}.", f"పొడవు నుంచి పొట్టి వరకు: {hs_}.", check=ho[3])
Q(S, HT[0] + " How many friends are taller than B?", HT[1] + " B కంటే ఎంత మంది పొడవు?", [ho.index("B"), 1, 3, 4], f"Tallest to shortest: {hs_}.", f"పొడవు నుంచి పొట్టి వరకు: {hs_}.", check=ho.index("B"))
# inequalities, checked over every value 0..6
OPS = {">": lambda a, b: a > b, "<": lambda a, b: a < b, "≥": lambda a, b: a >= b, "≤": lambda a, b: a <= b, "=": lambda a, b: a == b}
def ineq(chain, c1, c2):
    vs = [chain[i] for i in range(0, len(chain), 2)]; ops = [chain[i] for i in range(1, len(chain), 2)]
    names = sorted(set(vs)); ok = []
    for vals in itertools.product(range(7), repeat=len(names)):
        d = dict(zip(names, vals))
        if all(OPS[o](d[a], d[b]) for a, o, b in zip(vs, ops, vs[1:])): ok.append(d)
    t = lambda c: all(OPS[c[1]](d[c[0]], d[c[2]]) for d in ok)
    f1, f2 = t(c1), t(c2)
    either = not f1 and not f2 and all(OPS[c1[1]](d[c1[0]], d[c1[2]]) or OPS[c2[1]](d[c2[0]], d[c2[2]]) for d in ok) and c1[0] == c2[0] and c1[2] == c2[2]
    return "both" if f1 and f2 else "one" if f1 else "two" if f2 else "either" if either else "neither"
def IQ(chain, c1, c2, why_en, why_te, opts=("one", "two", "both", "neither")):
    r = ineq(chain, c1, c2); order = [r] + [k for k in opts if k != r][:3]
    st = " ".join(chain); a = " ".join(c1); b = " ".join(c2)
    Q(S, f"Statement: {st}. Conclusions: I. {a}, II. {b}", f"ప్రకటన: {st}. నిర్ధారణలు: I. {a}, II. {b}", [O[k] for k in order], why_en, why_te)
IQ(list("P>Q") + ["≥", "R", "=", "S", "<", "T"], ("P", ">", "S"), ("T", ">", "Q"), "P > Q ≥ R = S gives P > S. T and Q are not linked in one direction.", "P > Q ≥ R = S నుంచి P > S. T, Q ఒకే దిశలో అనుసంధానం కాలేదు.")
IQ(["A", "≥", "B", "=", "C", "≥", "D"], ("A", "≥", "D"), ("B", ">", "D"), "A ≥ B = C ≥ D gives A ≥ D; B may equal D, so II is not certain.", "A ≥ B = C ≥ D నుంచి A ≥ D; B, D సమానం కావచ్చు; కాబట్టి II ఖచ్చితం కాదు.")
IQ(["M", "<", "N", "≤", "O", "<", "P"], ("M", "<", "P"), ("N", "<", "P"), "M < N ≤ O < P gives both M < P and N < P.", "M < N ≤ O < P నుంచి M < P, N < P రెండూ వస్తాయి.")
IQ(["X", ">", "Y", "<", "Z"], ("X", ">", "Z"), ("Z", ">", "X"), "Y is smaller than both, so X and Z are not compared. Either X > Z, or Z ≥ X, so neither 'greater than' is certain.", "Y రెండింటికంటే చిన్నది; X, Z పోల్చలేం; కాబట్టి ఏ 'పెద్దది' ఖచ్చితం కాదు.")
IQ(["K", "=", "L", "≥", "M", ">", "N"], ("K", ">", "N"), ("L", ">", "M"), "K = L ≥ M > N gives K > N; L may equal M, so II is not certain.", "K = L ≥ M > N నుంచి K > N; L, M సమానం కావచ్చు; కాబట్టి II ఖచ్చితం కాదు.")
# data sufficiency
DSO = [("Both statements together are needed", "రెండు ప్రకటనలూ కలిపి కావాలి"), ("Statement I alone is enough", "ప్రకటన I ఒక్కటే చాలు"),
       ("Statement II alone is enough", "ప్రకటన II ఒక్కటే చాలు"), ("Both together are not enough", "రెండూ కలిపినా సరిపోవు")]
Q(S, "What is Anil's age? I. Anil is 5 years older than Bala. II. Bala is 20 years old.", "అనిల్ వయసు ఎంత? I. అనిల్, బాల కంటే 5 ఏళ్లు పెద్ద. II. బాల వయసు 20 ఏళ్లు.", DSO,
  "I gives only the gap and II gives only Bala's age; together: 20 + 5 = 25.", "I తేడాను మాత్రమే, II బాల వయసును మాత్రమే ఇస్తాయి; రెండూ కలిపి: 20 + 5 = 25.")
Q(S, "On which day of the week is Rani's birthday this year? I. Her birthday is two days after Monday. II. Her brother's birthday is on Friday.",
  "ఈ ఏడాది రాణి పుట్టినరోజు ఏ వారం? I. ఆమె పుట్టినరోజు సోమవారం తర్వాత రెండో రోజు. II. ఆమె సోదరుడి పుట్టినరోజు శుక్రవారం.",
  [DSO[1], DSO[0], DSO[2], DSO[3]], "I alone gives Wednesday. II is about her brother and does not help.", "I ఒక్కటే బుధవారం అని చెబుతుంది. II ఆమె సోదరుడి గురించి; సహాయపడదు.")
