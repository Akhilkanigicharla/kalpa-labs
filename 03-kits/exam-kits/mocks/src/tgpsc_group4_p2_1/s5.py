from qlib import *
from fractions import Fraction as F
import math
S = 4   # Numerical and arithmetical abilities: every answer is computed here
def N(en, te, opts, val, ee, et): Q(S, en, te, opts, ee, et, check=val)
N("What is the HCF of 84 and 126?", "84, 126 ల గ.సా.భా ఎంత?", [42, 21, 14, 252], math.gcd(84, 126), "84 = 2² × 3 × 7, 126 = 2 × 3² × 7; HCF = 2 × 3 × 7 = 42.", "84 = 2² × 3 × 7, 126 = 2 × 3² × 7; గ.సా.భా = 2 × 3 × 7 = 42.")
N("What is the LCM of 12, 18 and 30?", "12, 18, 30 ల క.సా.గు ఎంత?", [180, 90, 360, 60], math.lcm(12, 18, 30), "12 = 2² × 3, 18 = 2 × 3², 30 = 2 × 3 × 5; LCM = 2² × 3² × 5 = 180.", "12 = 2² × 3, 18 = 2 × 3², 30 = 2 × 3 × 5; క.సా.గు = 2² × 3² × 5 = 180.")
N("Simplify: 48 ÷ 6 × 4 + 12 − 5", "సూక్ష్మీకరించండి: 48 ÷ 6 × 4 + 12 − 5", [39, 9, 15, 41], int(48 / 6 * 4 + 12 - 5), "Division and multiplication from left to right: 48 ÷ 6 = 8, 8 × 4 = 32; then 32 + 12 − 5 = 39.", "భాగహారం, గుణకారం ఎడమ నుంచి కుడికి: 48 ÷ 6 = 8, 8 × 4 = 32; తర్వాత 32 + 12 − 5 = 39.")
N("Which value is closest to 39.97% of 600.12?", "600.12 లో 39.97% కు దగ్గరి విలువ ఏది?", [240, 200, 260, 220], int(round(0.3997 * 600.12, -1)), "About 40% of 600 = 240.", "సుమారు 600 లో 40% = 240.")
c = [n for n in (2849, 2850, 2851, 2852) if n % 11 == 0]
N("Which of these numbers is divisible by 11?", "కింది సంఖ్యల్లో 11 తో నిశ్శేషంగా భాగించబడేది ఏది?", [2849, 2850, 2851, 2852], c[0] if len(c) == 1 else None, "For 2849: (2 + 4) − (8 + 9) = −11, a multiple of 11. Indeed 2849 = 11 × 259.", "2849 కు: (2 + 4) − (8 + 9) = −11, ఇది 11 గుణిజం. నిజానికి 2849 = 11 × 259.")
N("What is 25% of 480 plus 40% of 150?", "480 లో 25%, 150 లో 40% ల మొత్తం ఎంత?", [180, 160, 170, 190], int(480 * .25 + 150 * .4), "120 + 60 = 180.", "120 + 60 = 180.")
N("The price of a bag rises from ₹800 to ₹920. What is the percentage increase?", "ఒక సంచి ధర ₹800 నుంచి ₹920 కి పెరిగింది. శాతం పెరుగుదల ఎంత?", ["15%", "12%", "13%", "20%"], f"{(920 - 800) * 100 // 800}%", "Increase 120; 120 ÷ 800 × 100 = 15%.", "పెరుగుదల 120; 120 ÷ 800 × 100 = 15%.")
N("₹1,200 is divided between two people in the ratio 3 : 5. What is the larger share?", "₹1,200 ను ఇద్దరి మధ్య 3 : 5 నిష్పత్తిలో పంచారు. పెద్ద వాటా ఎంత?", ["₹750", "₹450", "₹720", "₹800"], f"₹{1200 * 5 // 8}", "1200 × 5/8 = 750.", "1200 × 5/8 = 750.")
r = F(2, 3) * F(4, 5)
N("If a : b = 2 : 3 and b : c = 4 : 5, what is a : c?", "a : b = 2 : 3, b : c = 4 : 5 అయితే a : c ఎంత?", ["8 : 15", "2 : 5", "6 : 5", "4 : 3"], f"{r.numerator} : {r.denominator}", "a/c = (2/3) × (4/5) = 8/15.", "a/c = (2/3) × (4/5) = 8/15.")
N("What is the average of 12, 15, 18, 21 and 24?", "12, 15, 18, 21, 24 ల సగటు ఎంత?", [18, 17, 19, 20], sum([12, 15, 18, 21, 24]) // 5, "Sum 90 ÷ 5 = 18.", "మొత్తం 90 ÷ 5 = 18.")
N("The average of five numbers is 40. When one number is removed, the average of the rest is 38. Which number was removed?", "ఐదు సంఖ్యల సగటు 40. ఒక సంఖ్యను తీసేస్తే మిగతా వాటి సగటు 38. తీసేసిన సంఖ్య ఏది?", [48, 42, 38, 2], 5 * 40 - 4 * 38, "5 × 40 − 4 × 38 = 200 − 152 = 48.", "5 × 40 − 4 × 38 = 200 − 152 = 48.")
N("An article bought for ₹500 is sold for ₹575. What is the profit percentage?", "₹500 కు కొన్న వస్తువును ₹575 కు అమ్మారు. లాభ శాతం ఎంత?", ["15%", "75%", "13%", "12.5%"], f"{(575 - 500) * 100 // 500}%", "Profit 75; 75 ÷ 500 × 100 = 15%.", "లాభం 75; 75 ÷ 500 × 100 = 15%.")
N("A shirt marked ₹1,200 is sold at a 15% discount. What is the selling price?", "₹1,200 ప్రకటిత ధర గల చొక్కాను 15% డిస్కౌంట్‌తో అమ్మారు. అమ్మిన ధర ఎంత?", ["₹1,020", "₹1,080", "₹1,185", "₹180"], f"₹{1200 * 85 // 100:,}", "1200 × 0.85 = 1020.", "1200 × 0.85 = 1020.")
N("Two successive discounts of 20% and 10% are equal to a single discount of:", "వరుసగా 20%, 10% డిస్కౌంట్లు ఏ ఒక్క డిస్కౌంట్‌కు సమానం?", ["28%", "30%", "25%", "32%"], f"{round(100 - 100 * .8 * .9)}%", "100 × 0.8 × 0.9 = 72, so the discount is 28%.", "100 × 0.8 × 0.9 = 72; కాబట్టి డిస్కౌంట్ 28%.")
N("What is the simple interest on ₹5,000 at 8% a year for 3 years?", "₹5,000 పై సంవత్సరానికి 8% చొప్పున 3 ఏళ్లకు బారువడ్డీ ఎంత?", ["₹1,200", "₹1,000", "₹1,260", "₹400"], f"₹{5000 * 8 * 3 // 100:,}", "5000 × 8 × 3 ÷ 100 = 1200.", "5000 × 8 × 3 ÷ 100 = 1200.")
N("What is the compound interest on ₹10,000 at 10% a year for 2 years?", "₹10,000 పై సంవత్సరానికి 10% చొప్పున 2 ఏళ్లకు చక్రవడ్డీ ఎంత?", ["₹2,100", "₹2,000", "₹2,200", "₹1,100"], f"₹{round(10000 * 1.1 ** 2 - 10000):,}", "10000 × 1.1 × 1.1 = 12100; interest = 2100.", "10000 × 1.1 × 1.1 = 12100; వడ్డీ = 2100.")
N("A sum doubles in 8 years at simple interest. What is the rate of interest a year?", "బారువడ్డీలో ఒక మొత్తం 8 ఏళ్లలో రెట్టింపు అవుతుంది. సంవత్సర వడ్డీ రేటు ఎంత?", ["12.5%", "8%", "10%", "16%"], f"{100 / 8:g}%", "Interest = principal in 8 years: 100% ÷ 8 = 12.5%.", "8 ఏళ్లలో వడ్డీ = అసలు: 100% ÷ 8 = 12.5%.")
t = F(1) / (F(1, 12) + F(1, 18))
N("A can finish a work in 12 days and B in 18 days. In how many days can they finish it together?", "ఒక పనిని A 12 రోజుల్లో, B 18 రోజుల్లో పూర్తి చేస్తారు. ఇద్దరూ కలిసి ఎన్ని రోజుల్లో పూర్తి చేస్తారు?", ["7.2 days", "15 days", "6 days", "8 days"], f"{float(t):g} days",
  "Take the work as 36 units: A does 3 a day, B 2 a day, together 5 a day; 36 ÷ 5 = 7.2 days.", "పనిని 36 యూనిట్లుగా తీసుకోండి: A రోజుకు 3, B రోజుకు 2, కలిసి 5; 36 ÷ 5 = 7.2 రోజులు.")
N("12 men can build a wall in 15 days. How many days will 18 men take?", "12 మంది 15 రోజుల్లో ఒక గోడ కడతారు. 18 మంది ఎన్ని రోజుల్లో కడతారు?", [10, 12, 20, 9], 12 * 15 // 18, "12 × 15 = 18 × d, so d = 10.", "12 × 15 = 18 × d; కాబట్టి d = 10.")
fill = F(1) / (F(1, 6) - F(1, 9))
N("A pipe fills a tank in 6 hours and another empties it in 9 hours. With both open, how long does the empty tank take to fill?", "ఒక పైపు ట్యాంకును 6 గంటల్లో నింపుతుంది; మరొకటి 9 గంటల్లో ఖాళీ చేస్తుంది. రెండూ తెరిస్తే ఖాళీ ట్యాంకు నిండటానికి ఎంత సమయం?", ["18 hours", "15 hours", "3 hours", "12 hours"], f"{fill} hours",
  "1/6 − 1/9 = 1/18 of the tank an hour, so 18 hours.", "గంటకు 1/6 − 1/9 = 1/18 ట్యాంకు; కాబట్టి 18 గంటలు.")
N("What is 72 km/h in metres per second?", "72 కి.మీ./గం. ను మీటర్లు/సెకనులో చెప్పండి.", ["20 m/s", "25 m/s", "7.2 m/s", "36 m/s"], f"{72 * 5 // 18} m/s", "72 × 5/18 = 20.", "72 × 5/18 = 20.")
N("A train 240 m long runs at 54 km/h. How long does it take to pass a pole?", "240 మీ. పొడవైన రైలు 54 కి.మీ./గం. వేగంతో వెళ్తోంది. ఒక స్తంభాన్ని దాటడానికి ఎంత సమయం?", ["16 seconds", "15 seconds", "18 seconds", "24 seconds"], f"{240 // (54 * 5 // 18)} seconds",
  "54 km/h = 15 m/s; 240 ÷ 15 = 16 seconds.", "54 కి.మీ./గం. = 15 మీ./సె.; 240 ÷ 15 = 16 సెకన్లు.")
N("A car goes from A to B at 40 km/h and returns at 60 km/h. What is its average speed for the whole journey?", "ఒక కారు A నుంచి B కి 40 కి.మీ./గం., తిరిగి 60 కి.మీ./గం. వేగంతో వెళ్లింది. మొత్తం ప్రయాణంలో సగటు వేగం ఎంత?", ["48 km/h", "50 km/h", "45 km/h", "52 km/h"], f"{2 * 40 * 60 // 100} km/h",
  "Equal distances: 2 × 40 × 60 ÷ (40 + 60) = 48.", "సమాన దూరాలు: 2 × 40 × 60 ÷ (40 + 60) = 48.")
N("A boat goes 18 km/h downstream and 12 km/h upstream. What is its speed in still water?", "ఒక పడవ ప్రవాహ దిశలో గంటకు 18 కి.మీ., ఎదురుగా గంటకు 12 కి.మీ. వెళ్తుంది. నిశ్చల నీటిలో దాని వేగం ఎంత?", ["15 km/h", "3 km/h", "6 km/h", "30 km/h"], f"{(18 + 12) // 2} km/h",
  "(18 + 12) ÷ 2 = 15.", "(18 + 12) ÷ 2 = 15.")
N("What is the area of a rectangle 24 m long and 15 m wide?", "24 మీ. పొడవు, 15 మీ. వెడల్పు గల దీర్ఘచతురస్ర వైశాల్యం ఎంత?", ["360 m²", "78 m²", "39 m²", "720 m²"], f"{24 * 15} m²", "24 × 15 = 360.", "24 × 15 = 360.")
N("What is the area of a circle of radius 7 cm? (Take π = 22/7.)", "7 సెం.మీ. వ్యాసార్ధం గల వృత్త వైశాల్యం ఎంత? (π = 22/7 గా తీసుకోండి.)", ["154 cm²", "44 cm²", "49 cm²", "308 cm²"], f"{22 * 7 * 7 // 7} cm²", "22/7 × 7 × 7 = 154.", "22/7 × 7 × 7 = 154.")
N("What is the volume of a box 8 cm long, 5 cm wide and 4 cm high?", "8 సెం.మీ. పొడవు, 5 సెం.మీ. వెడల్పు, 4 సెం.మీ. ఎత్తు గల పెట్టె ఘనపరిమాణం ఎంత?", ["160 cm³", "17 cm³", "80 cm³", "184 cm³"], f"{8 * 5 * 4} cm³", "8 × 5 × 4 = 160.", "8 × 5 × 4 = 160.")
T = {"Jan": 120, "Feb": 150, "Mar": 135, "Apr": 180, "May": 165}
TT = "Sales of a shop (units): Jan 120, Feb 150, Mar 135, Apr 180, May 165."; TTe = "ఒక దుకాణం అమ్మకాలు (యూనిట్లు): జనవరి 120, ఫిబ్రవరి 150, మార్చి 135, ఏప్రిల్ 180, మే 165."
N(TT + " What are the average monthly sales?", TTe + " నెలసరి సగటు అమ్మకాలు ఎంత?", [150, 145, 155, 160], sum(T.values()) // 5, "Total 750 ÷ 5 = 150.", "మొత్తం 750 ÷ 5 = 150.")
pc = F(T["Apr"] - T["Mar"], T["Mar"]) * 100
N(TT + " By what percentage did sales rise from March to April?", TTe + " మార్చి నుంచి ఏప్రిల్‌కు అమ్మకాలు ఎంత శాతం పెరిగాయి?", ["33⅓%", "25%", "45%", "30%"], "33⅓%" if pc == F(100, 3) else None,
  "Rise 45; 45 ÷ 135 = 1/3 = 33⅓%.", "పెరుగుదల 45; 45 ÷ 135 = 1/3 = 33⅓%.")
g = math.gcd(T["Feb"], T["May"])
N(TT + " What is the ratio of February sales to May sales?", TTe + " ఫిబ్రవరి అమ్మకాలకు, మే అమ్మకాలకు నిష్పత్తి ఎంత?", ["10 : 11", "11 : 10", "5 : 6", "6 : 5"], f"{T['Feb'] // g} : {T['May'] // g}", "150 : 165 = 10 : 11 (divide by 15).", "150 : 165 = 10 : 11 (15 తో భాగించండి).")
