import { TA } from './foods-ta.js';

// Kalpa Thali seed food list: common Indian home, tiffin, street and diaspora foods.
// Values are per 100 g of the food as eaten (cooked, home style, "normal" oil), rounded.
// Source status: "est" = compiled estimate from published Indian food tables and recipe maths,
// NOT yet cross-checked row by row. Every row must pass the 3-source check (our value, USDA FDC,
// IFCT 2017 / INDB) in n8n/thali-food-data-qa.json before launch (roadmap A478). Telugu and Hindi
// names need a native speaker check, the same as Bhasha Kids (C94).
//
// Row: [id, english, telugu, hindi, aliases (roman, space separated), kcal, protein g, carbs g, fat g, fibre g,
//       default unit, { unit: grams }, tags]
// Tags: v = vegetarian, e = egg, n = non-veg, oil = oil level applies, vrat = usual fasting food,
//       s = south, nI = north, w = west, e2 = east, sweet, drink, fruit, snack, protein

const ROWS = [
  // Breads
  ['roti', 'Roti / chapati', 'చపాతీ', 'रोटी', 'chapati chapathi phulka phulka roti fulka', 264, 9, 50, 3.5, 8, 'piece', { piece: 40 }, 'v nI'],
  ['paratha', 'Plain paratha', 'పరాటా', 'पराठा', 'parotta paratha parantha', 326, 8, 45, 13, 6, 'piece', { piece: 60 }, 'v nI oil'],
  ['aloo-paratha', 'Aloo paratha', 'ఆలూ పరాటా', 'आलू पराठा', 'aloo paratha alu parantha', 260, 6, 35, 11, 4, 'piece', { piece: 110 }, 'v nI oil'],
  ['puri', 'Puri', 'పూరీ', 'पूरी', 'poori puri', 340, 7, 42, 16, 3, 'piece', { piece: 25 }, 'v oil'],
  ['naan', 'Naan', 'నాన్', 'नान', 'naan nan butter naan', 290, 9, 50, 6, 2, 'piece', { piece: 90 }, 'v nI'],
  ['bhatura', 'Bhatura', 'భటూరా', 'भटूरा', 'bhatura bhature', 330, 7, 45, 14, 2, 'piece', { piece: 70 }, 'v nI oil'],
  ['jowar-roti', 'Jowar roti', 'జొన్న రొట్టె', 'ज्वार की रोटी', 'jonna rotte jowar bhakri jolada', 230, 7, 46, 2, 6, 'piece', { piece: 50 }, 'v s w'],
  ['bajra-roti', 'Bajra roti', 'సజ్జ రొట్టె', 'बाजरे की रोटी', 'sajja rotte bajra bhakri', 260, 7, 48, 4, 7, 'piece', { piece: 50 }, 'v w nI'],
  ['ragi-mudde', 'Ragi ball (mudde / sangati)', 'రాగి సంగటి', 'रागी मुद्दे', 'ragi mudde ragi sangati ragi ball', 110, 2.5, 24, 0.5, 3, 'piece', { piece: 150 }, 'v s'],
  ['thepla', 'Thepla', 'తేప్లా', 'थेपला', 'thepla methi thepla', 300, 8, 42, 11, 6, 'piece', { piece: 40 }, 'v w oil'],
  ['bread-white', 'White bread', 'బ్రెడ్', 'ब्रेड', 'bread white bread slice', 265, 9, 49, 3.2, 2.5, 'slice', { slice: 25 }, 'v'],
  ['bread-brown', 'Brown bread', 'బ్రౌన్ బ్రెడ్', 'ब्राउन ब्रेड', 'brown bread wheat bread', 247, 10, 41, 4.2, 6, 'slice', { slice: 25 }, 'v'],

  // Rice
  ['rice', 'White rice (cooked)', 'అన్నం', 'चावल', 'rice annam chawal bhaat sadam cooked rice', 130, 2.7, 28, 0.3, 0.4, 'katori', { katori: 150, plate: 250 }, 'v'],
  ['brown-rice', 'Brown rice (cooked)', 'బ్రౌన్ రైస్', 'ब्राउन चावल', 'brown rice', 112, 2.3, 23.5, 0.8, 1.8, 'katori', { katori: 150 }, 'v'],
  ['jeera-rice', 'Jeera rice', 'జీరా రైస్', 'जीरा राइस', 'jeera rice', 160, 3, 29, 3.5, 0.6, 'katori', { katori: 150 }, 'v nI oil'],
  ['veg-biryani', 'Veg biryani', 'వెజ్ బిర్యానీ', 'वेज बिरयानी', 'veg biryani vegetable biryani', 160, 3.5, 25, 5, 1.5, 'plate', { plate: 250, katori: 150 }, 'v oil'],
  ['chicken-biryani', 'Chicken biryani', 'చికెన్ బిర్యానీ', 'चिकन बिरयानी', 'chicken biryani biriyani dum biryani', 180, 9, 22, 6.5, 1, 'plate', { plate: 300, katori: 150 }, 'n oil protein'],
  ['mutton-biryani', 'Mutton biryani', 'మటన్ బిర్యానీ', 'मटन बिरयानी', 'mutton biryani gosht biryani', 200, 9, 21, 9, 1, 'plate', { plate: 300, katori: 150 }, 'n oil protein'],
  ['curd-rice', 'Curd rice', 'పెరుగన్నం', 'दही चावल', 'curd rice perugu annam thayir sadam daddojanam', 120, 3.5, 18, 3.5, 0.3, 'katori', { katori: 200 }, 'v s'],
  ['lemon-rice', 'Lemon rice', 'పులిహోర (నిమ్మ)', 'नींबू चावल', 'lemon rice nimmakaya pulihora chitranna', 175, 3, 30, 5, 1, 'katori', { katori: 150 }, 'v s oil'],
  ['pulihora', 'Tamarind rice (pulihora)', 'పులిహోర', 'इमली चावल', 'pulihora puliyogare tamarind rice', 190, 3, 31, 6, 1.5, 'katori', { katori: 150 }, 'v s oil'],
  ['khichdi', 'Moong dal khichdi', 'కిచిడీ', 'खिचड़ी', 'khichdi khichadi kichidi', 120, 4.5, 20, 2.5, 2, 'katori', { katori: 200 }, 'v'],
  ['pongal', 'Ven pongal', 'పొంగలి', 'पोंगल', 'pongal ven pongal khara pongal', 150, 4.5, 21, 5.5, 1.5, 'katori', { katori: 200 }, 'v s'],
  ['bisi-bele-bath', 'Bisi bele bath', 'బిసి బేళే బాత్', 'बिसी बेले भात', 'bisi bele bath bisibelebath', 140, 4.5, 21, 4.5, 2.5, 'katori', { katori: 200 }, 'v s'],
  ['veg-pulao', 'Veg pulao', 'వెజ్ పులావ్', 'वेज पुलाव', 'pulao pulav veg pulao', 150, 3, 25, 4.5, 1.5, 'katori', { katori: 150, plate: 250 }, 'v oil'],
  ['fried-rice', 'Veg fried rice', 'ఫ్రైడ్ రైస్', 'फ्राइड राइस', 'fried rice veg fried rice', 170, 3.5, 27, 5.5, 1.2, 'plate', { plate: 250, katori: 150 }, 'v oil'],

  // South tiffin
  ['idli', 'Idli', 'ఇడ్లీ', 'इडली', 'idli idly iddli', 130, 4, 27, 0.5, 1.2, 'piece', { piece: 40 }, 'v s'],
  ['dosa', 'Plain dosa', 'దోశ', 'डोसा', 'dosa dosai dose plain dosa', 165, 4, 26, 4.5, 1, 'piece', { piece: 80 }, 'v s oil'],
  ['masala-dosa', 'Masala dosa', 'మసాలా దోశ', 'मसाला डोसा', 'masala dosa', 190, 4, 27, 7, 2, 'piece', { piece: 180 }, 'v s oil'],
  ['rava-dosa', 'Rava dosa', 'రవ్వ దోశ', 'रवा डोसा', 'rava dosa ravva dosa', 200, 4, 28, 8, 1, 'piece', { piece: 100 }, 'v s oil'],
  ['pesarattu', 'Pesarattu', 'పెసరట్టు', 'पेसरट्टू', 'pesarattu moong dosa green gram dosa', 180, 9, 24, 5, 4, 'piece', { piece: 100 }, 'v s oil protein'],
  ['uttapam', 'Uttapam', 'ఊతప్పం', 'उत्तपम', 'uttapam uthappam oothappam', 170, 4.5, 26, 5, 1.8, 'piece', { piece: 140 }, 'v s oil'],
  ['upma', 'Upma', 'ఉప్మా', 'उपमा', 'upma uppittu rava upma', 150, 3.5, 22, 5, 1.5, 'katori', { katori: 180 }, 'v s oil'],
  ['poha', 'Poha', 'అటుకుల ఉప్మా', 'पोहा', 'poha atukulu aval kanda poha', 155, 3, 26, 4.5, 1.5, 'katori', { katori: 150 }, 'v w oil'],
  ['vada', 'Medu vada', 'గారె', 'मेदु वड़ा', 'vada vadai garelu gare medu vada', 290, 9, 27, 16, 4, 'piece', { piece: 50 }, 'v s oil'],
  ['appam', 'Appam', 'అప్పం', 'अप्पम', 'appam palappam', 120, 2, 24, 1.8, 0.8, 'piece', { piece: 60 }, 'v s'],
  ['puttu', 'Puttu', 'పుట్టు', 'पुट्टू', 'puttu', 170, 3.5, 35, 2, 2.5, 'katori', { katori: 120 }, 'v s'],
  ['sambar', 'Sambar', 'సాంబారు', 'सांभर', 'sambar sambhar saambar', 65, 3, 9, 2, 2.5, 'katori', { katori: 150 }, 'v s'],
  ['rasam', 'Rasam', 'చారు', 'रसम', 'rasam charu saaru', 30, 1, 4.5, 1, 0.6, 'katori', { katori: 150 }, 'v s'],
  ['coconut-chutney', 'Coconut chutney', 'కొబ్బరి చట్నీ', 'नारियल चटनी', 'coconut chutney kobbari chutney', 190, 2.5, 8, 16, 5, 'tbsp', { tbsp: 15, katori: 60 }, 'v s'],
  ['peanut-chutney', 'Peanut chutney', 'పల్లీ చట్నీ', 'मूंगफली चटनी', 'peanut chutney palli chutney groundnut chutney verusenaga', 264, 9, 12, 20, 4, 'tbsp', { tbsp: 15, katori: 60 }, 'v s'],
  ['tomato-chutney', 'Tomato chutney', 'టమాటా పచ్చడి', 'टमाटर चटनी', 'tomato chutney tomato pachadi', 90, 1.5, 9, 5.5, 2, 'tbsp', { tbsp: 15, katori: 60 }, 'v s oil'],
  ['pickle', 'Pickle in oil (avakaya)', 'ఆవకాయ', 'अचार', 'pickle avakaya achar pachadi mango pickle', 230, 1.5, 6, 22, 2.5, 'tbsp', { tbsp: 15 }, 'v'],

  // Dal, curries, veg
  ['pappu', 'Plain dal (pappu)', 'పప్పు', 'दाल', 'pappu dal daal toor dal plain dal paruppu', 95, 6, 13, 2, 3, 'katori', { katori: 150 }, 'v protein'],
  ['dal-tadka', 'Dal tadka / dal fry', 'దాల్ తడ్కా', 'दाल तड़का', 'dal tadka dal fry tadka dal', 110, 5.5, 13, 3.5, 3, 'katori', { katori: 150 }, 'v nI oil protein'],
  ['moong-dal', 'Moong dal', 'పెసర పప్పు', 'मूंग दाल', 'moong dal pesara pappu', 90, 6, 12.5, 1.8, 3, 'katori', { katori: 150 }, 'v protein'],
  ['dal-makhani', 'Dal makhani', 'దాల్ మఖనీ', 'दाल मखनी', 'dal makhani', 150, 6, 14, 8, 4, 'katori', { katori: 150 }, 'v nI protein'],
  ['chole', 'Chole / chana masala', 'చోలే', 'छोले', 'chole chana masala chhole senagalu', 140, 6.5, 17, 5, 5, 'katori', { katori: 150 }, 'v nI oil protein'],
  ['rajma', 'Rajma', 'రాజ్మా', 'राजमा', 'rajma rajmah', 125, 6, 16, 4, 5, 'katori', { katori: 150 }, 'v nI oil protein'],
  ['kadhi', 'Kadhi', 'కడీ', 'कढ़ी', 'kadhi kadi majjiga pulusu', 85, 3, 7, 5, 0.5, 'katori', { katori: 150 }, 'v nI w'],
  ['palak-paneer', 'Palak paneer', 'పాలక్ పనీర్', 'पालक पनीर', 'palak paneer', 145, 7, 5, 11, 2, 'katori', { katori: 150 }, 'v nI oil protein'],
  ['paneer-butter-masala', 'Paneer butter masala', 'పనీర్ బటర్ మసాలా', 'पनीर बटर मसाला', 'paneer butter masala paneer makhani', 230, 8, 9, 18, 1.5, 'katori', { katori: 150 }, 'v nI oil protein'],
  ['matar-paneer', 'Matar paneer', 'మటర్ పనీర్', 'मटर पनीर', 'matar paneer mutter paneer', 170, 7.5, 8, 12, 2.5, 'katori', { katori: 150 }, 'v nI oil protein'],
  ['aloo-gobi', 'Aloo gobi', 'ఆలూ గోబీ', 'आलू गोभी', 'aloo gobi alu gobi', 100, 2.5, 11, 5, 3, 'katori', { katori: 150 }, 'v nI oil'],
  ['bhindi', 'Bhindi fry (okra)', 'బెండకాయ వేపుడు', 'भिंडी', 'bhindi okra bendakaya vepudu bhindi fry', 110, 2.5, 9, 7, 3.5, 'katori', { katori: 100 }, 'v oil'],
  ['mixed-veg', 'Mixed veg curry', 'కూరగాయల కూర', 'मिक्स वेज', 'mixed veg curry kura sabzi sabji', 95, 2.5, 9, 5.5, 3, 'katori', { katori: 150 }, 'v oil'],
  ['aloo-curry', 'Potato curry / fry', 'బంగాళదుంప కూర', 'आलू की सब्जी', 'aloo curry potato fry bangaladumpa aloo sabzi', 130, 2, 16, 6.5, 2, 'katori', { katori: 150 }, 'v oil'],
  ['brinjal-curry', 'Brinjal curry (gutti vankaya)', 'గుత్తి వంకాయ', 'बैंगन', 'brinjal curry gutti vankaya baingan bharta vankaya', 130, 2.5, 8, 10, 3.5, 'katori', { katori: 150 }, 'v oil'],
  ['dondakaya', 'Ivy gourd fry (dondakaya)', 'దొండకాయ వేపుడు', 'कुंदरू', 'dondakaya tindora kundru', 110, 2, 7, 8, 3, 'katori', { katori: 100 }, 'v s oil'],
  ['cabbage-curry', 'Cabbage poriyal / kura', 'క్యాబేజీ కూర', 'पत्ता गोभी', 'cabbage curry cabbage poriyal patta gobhi', 85, 2, 7, 5.5, 2.5, 'katori', { katori: 150 }, 'v oil'],
  ['avial', 'Avial', 'అవియల్', 'अवियल', 'avial aviyal', 110, 2.5, 7, 8, 3, 'katori', { katori: 150 }, 'v s'],
  ['soya-curry', 'Soya chunks curry', 'సోయా కూర', 'सोया चंक्स', 'soya chunks meal maker soya curry', 120, 11, 8, 5, 3, 'katori', { katori: 150 }, 'v oil protein'],
  ['raita', 'Raita', 'రైతా', 'रायता', 'raita pachadi perugu pachadi', 70, 3, 5, 4, 0.5, 'katori', { katori: 100 }, 'v'],
  ['salad', 'Green salad', 'సలాడ్', 'सलाद', 'salad green salad cucumber salad kachumber', 22, 1, 4.5, 0.2, 1.4, 'katori', { katori: 100 }, 'v vrat'],
  ['sprouts', 'Sprouts salad', 'మొలకలు', 'अंकुरित सलाद', 'sprouts molakalu moong sprouts', 60, 4, 9, 0.6, 2.5, 'katori', { katori: 100 }, 'v protein'],

  // Egg, meat, fish
  ['egg-boiled', 'Boiled egg', 'ఉడికించిన గుడ్డు', 'उबला अंडा', 'egg boiled egg anda guddu kodiguddu', 155, 13, 1.1, 11, 0, 'piece', { piece: 50 }, 'e protein'],
  ['omelette', 'Omelette (2 eggs)', 'ఆమ్లెట్', 'ऑमलेट', 'omelette omlet amlet', 180, 11, 2, 14, 0.3, 'piece', { piece: 110 }, 'e oil protein'],
  ['egg-bhurji', 'Egg bhurji', 'ఎగ్ బుర్జీ', 'अंडा भुर्जी', 'egg bhurji anda bhurji scrambled egg egg podimas', 200, 12, 3, 15.5, 0.5, 'katori', { katori: 100 }, 'e oil protein'],
  ['egg-curry', 'Egg curry', 'గుడ్డు కూర', 'अंडा करी', 'egg curry guddu kura anda curry', 150, 8, 5, 11, 1, 'katori', { katori: 150 }, 'e oil protein'],
  ['chicken-curry', 'Chicken curry', 'చికెన్ కూర', 'चिकन करी', 'chicken chicken curry kodi kura murgh', 160, 14, 4, 10, 1, 'katori', { katori: 150 }, 'n oil protein'],
  ['butter-chicken', 'Butter chicken', 'బటర్ చికెన్', 'बटर चिकन', 'butter chicken murgh makhani', 210, 13, 6, 15, 1, 'katori', { katori: 150 }, 'n nI oil protein'],
  ['tandoori-chicken', 'Tandoori chicken', 'తందూరి చికెన్', 'तंदूरी चिकन', 'tandoori chicken', 160, 25, 3, 5.5, 0.5, 'piece', { piece: 130 }, 'n nI protein'],
  ['chicken-tikka', 'Chicken tikka', 'చికెన్ టిక్కా', 'चिकन टिक्का', 'chicken tikka', 150, 24, 3, 5, 0.5, 'katori', { katori: 100, piece: 25 }, 'n protein'],
  ['chicken-65', 'Chicken 65', 'చికెన్ 65', 'चिकन 65', 'chicken 65 chicken fry', 250, 20, 10, 14.5, 0.5, 'katori', { katori: 100 }, 'n s oil protein'],
  ['chicken-breast', 'Grilled chicken breast', 'గ్రిల్డ్ చికెన్', 'ग्रिल्ड चिकन', 'grilled chicken chicken breast', 165, 31, 0, 3.6, 0, 'katori', { katori: 100 }, 'n protein'],
  ['mutton-curry', 'Mutton curry', 'మటన్ కూర', 'मटन करी', 'mutton mutton curry mamsam kura gosht', 200, 15, 4, 14, 1, 'katori', { katori: 150 }, 'n oil protein'],
  ['haleem', 'Haleem', 'హలీం', 'हलीम', 'haleem', 180, 12, 12, 9.5, 2, 'katori', { katori: 200 }, 'n protein'],
  ['fish-curry', 'Fish curry', 'చేపల పులుసు', 'मछली करी', 'fish fish curry chepala pulusu machli meen kuzhambu', 130, 13, 4, 7, 0.8, 'katori', { katori: 150 }, 'n oil protein'],
  ['fish-fry', 'Fish fry', 'చేప వేపుడు', 'मछली फ्राई', 'fish fry chepa vepudu', 220, 20, 6, 13, 0.3, 'piece', { piece: 80 }, 'n oil protein'],
  ['prawn-curry', 'Prawn curry', 'రొయ్యల కూర', 'झींगा करी', 'prawn curry royyalu jhinga shrimp curry', 130, 14, 4, 6.5, 0.8, 'katori', { katori: 150 }, 'n oil protein'],

  // Dairy and drinks
  ['paneer', 'Paneer (plain)', 'పనీర్', 'पनीर', 'paneer cottage cheese', 265, 18, 3, 20, 0, 'g', { piece: 20, katori: 100 }, 'v vrat protein'],
  ['curd', 'Curd / dahi', 'పెరుగు', 'दही', 'curd dahi perugu yogurt thayir', 61, 3.1, 4.7, 3.3, 0, 'katori', { katori: 150 }, 'v vrat protein'],
  ['buttermilk', 'Buttermilk', 'మజ్జిగ', 'छाछ', 'buttermilk majjiga chaas chaach mor', 24, 1.2, 2, 1.2, 0, 'glass', { glass: 250 }, 'v vrat drink'],
  ['milk', 'Milk (toned)', 'పాలు', 'दूध', 'milk paalu doodh', 58, 3.1, 4.8, 3, 0, 'glass', { glass: 250, cup: 150 }, 'v vrat drink protein'],
  ['tea', 'Tea with milk and sugar', 'టీ', 'चाय', 'tea chai chaya tea with sugar', 47, 1.5, 6.5, 1.6, 0, 'cup', { cup: 150, glass: 200 }, 'v drink'],
  ['coffee', 'Filter coffee', 'కాఫీ', 'कॉफी', 'coffee filter coffee kaapi', 50, 1.6, 6.8, 1.8, 0, 'cup', { cup: 150 }, 'v drink'],
  ['lassi', 'Sweet lassi', 'లస్సీ', 'लस्सी', 'lassi sweet lassi', 90, 3, 14, 2.5, 0, 'glass', { glass: 250 }, 'v vrat drink'],
  ['coconut-water', 'Coconut water', 'కొబ్బరి నీళ్లు', 'नारियल पानी', 'coconut water kobbari neellu nariyal pani elaneer', 19, 0.7, 3.7, 0.2, 1.1, 'glass', { glass: 250 }, 'v vrat drink'],
  ['sugarcane-juice', 'Sugarcane juice', 'చెరుకు రసం', 'गन्ने का रस', 'sugarcane juice cheruku rasam ganne ka ras', 73, 0.2, 18, 0.1, 0, 'glass', { glass: 250 }, 'v vrat drink'],
  ['lemon-water', 'Lemon water (sweet)', 'నిమ్మరసం', 'नींबू पानी', 'lemon water nimbu pani nimmarasam shikanji', 30, 0, 7.5, 0, 0, 'glass', { glass: 250 }, 'v vrat drink'],
  ['whey', 'Whey protein (in water)', 'వే ప్రోటీన్', 'व्हे प्रोटीन', 'whey protein shake scoop', 400, 78, 8, 6, 0, 'scoop', { scoop: 30 }, 'v protein'],
  ['oats', 'Oats porridge with milk', 'ఓట్స్', 'ओट्स', 'oats porridge oatmeal', 100, 4, 14, 3, 1.5, 'katori', { katori: 200 }, 'v'],

  // Snacks and street food
  ['samosa', 'Samosa', 'సమోసా', 'समोसा', 'samosa samsa', 290, 5, 32, 16, 3, 'piece', { piece: 80 }, 'v snack oil'],
  ['onion-pakora', 'Onion pakora / bajji', 'ఉల్లిపాయ పకోడీ', 'प्याज़ पकौड़ा', 'pakora pakoda pakodi bajji onion bajji bhajiya', 280, 6, 25, 17, 4, 'piece', { piece: 25, katori: 100 }, 'v snack oil'],
  ['mirchi-bajji', 'Mirchi bajji', 'మిర్చి బజ్జీ', 'मिर्ची पकौड़ा', 'mirchi bajji mirapakaya bajji mirchi bhaji', 230, 5, 22, 13.5, 3, 'piece', { piece: 50 }, 'v snack oil'],
  ['pani-puri', 'Pani puri (6)', 'పానీ పూరీ', 'पानी पूरी', 'pani puri golgappa puchka gupchup', 165, 3.5, 28, 4.5, 3, 'plate', { plate: 150 }, 'v snack'],
  ['bhel-puri', 'Bhel puri', 'భేల్ పూరీ', 'भेल पूरी', 'bhel puri bhel', 180, 4.5, 30, 5, 3, 'plate', { plate: 120 }, 'v snack'],
  ['pav-bhaji', 'Pav bhaji', 'పావ్ భాజీ', 'पाव भाजी', 'pav bhaji paav bhaji', 160, 4, 22, 6, 3, 'plate', { plate: 300 }, 'v w snack oil'],
  ['vada-pav', 'Vada pav', 'వడా పావ్', 'वड़ा पाव', 'vada pav wada pav', 280, 6, 36, 12, 3, 'piece', { piece: 140 }, 'v w snack oil'],
  ['misal-pav', 'Misal pav', 'మిసల్ పావ్', 'मिसल पाव', 'misal pav misal', 150, 6, 18, 6, 4, 'plate', { plate: 300 }, 'v w snack oil'],
  ['dhokla', 'Dhokla', 'ఢోక్లా', 'ढोकला', 'dhokla khaman', 160, 6, 24, 4.5, 2, 'piece', { piece: 30 }, 'v w snack'],
  ['murukku', 'Murukku / chakli', 'మురుకులు', 'चकली', 'murukku chakli jantikalu', 517, 8, 55, 29.5, 4, 'piece', { piece: 15 }, 'v snack oil'],
  ['namkeen', 'Mixture / namkeen', 'మిక్చర్', 'नमकीन', 'mixture namkeen bhujia chivda', 516, 12, 45, 32, 5, 'handful', { handful: 30, katori: 50 }, 'v snack'],
  ['roasted-chana', 'Roasted chana', 'పుట్నాల పప్పు', 'भुना चना', 'roasted chana putnalu bhuna chana', 362, 19, 58, 6, 17, 'handful', { handful: 30 }, 'v snack protein'],
  ['peanuts', 'Roasted peanuts', 'వేయించిన పల్లీలు', 'भुनी मूंगफली', 'peanuts palli groundnut moongphali verusenagalu', 567, 26, 16, 49, 8.5, 'handful', { handful: 30 }, 'v snack protein'],
  ['makhana', 'Roasted makhana', 'మఖానా', 'मखाना', 'makhana fox nuts phool makhana', 350, 9.7, 77, 0.1, 14, 'katori', { katori: 25 }, 'v vrat snack'],
  ['papad', 'Papad (roasted)', 'అప్పడం', 'पापड़', 'papad appadam pappadam', 350, 25, 60, 3.3, 10, 'piece', { piece: 12 }, 'v snack'],
  ['biscuit', 'Marie biscuit', 'బిస్కెట్', 'बिस्कुट', 'biscuit marie biscuit', 435, 7, 76, 11.5, 2, 'piece', { piece: 7 }, 'v snack'],
  ['maggi', 'Instant noodles (cooked)', 'మ్యాగీ', 'मैगी', 'maggi noodles instant noodles', 140, 3, 19, 6, 1, 'plate', { plate: 220 }, 'v snack'],
  ['pizza', 'Cheese pizza (slice)', 'పిజ్జా', 'पिज़्ज़ा', 'pizza', 262, 11, 33, 10, 2.3, 'slice', { slice: 100 }, 'v snack'],
  ['sabudana-khichdi', 'Sabudana khichdi', 'సగ్గుబియ్యం కిచిడీ', 'साबूदाना खिचड़ी', 'sabudana khichdi saggubiyyam', 190, 2, 30, 7, 1, 'katori', { katori: 150 }, 'v vrat oil'],
  ['sabudana-vada', 'Sabudana vada', 'సగ్గుబియ్యం వడ', 'साबूदाना वड़ा', 'sabudana vada', 280, 3, 35, 14, 1.5, 'piece', { piece: 50 }, 'v vrat oil snack'],

  // Sweets
  ['gulab-jamun', 'Gulab jamun', 'గులాబ్ జామూన్', 'गुलाब जामुन', 'gulab jamun jamun', 320, 5, 48, 12, 0.5, 'piece', { piece: 40 }, 'v sweet'],
  ['jalebi', 'Jalebi', 'జిలేబీ', 'जलेबी', 'jalebi jilebi', 413, 3, 62, 17, 0.5, 'piece', { piece: 25 }, 'v sweet'],
  ['rasgulla', 'Rasgulla', 'రసగుల్లా', 'रसगुल्ला', 'rasgulla rosogolla', 186, 4, 38, 2, 0, 'piece', { piece: 50 }, 'v e2 sweet'],
  ['kheer', 'Kheer / payasam', 'పాయసం', 'खीर', 'kheer payasam payasa semiya payasam', 140, 3.8, 20, 5, 0.3, 'katori', { katori: 150 }, 'v vrat sweet'],
  ['laddu', 'Laddu (besan / boondi)', 'లడ్డూ', 'लड्डू', 'laddu ladoo boondi laddu besan laddu', 450, 8, 55, 22, 2, 'piece', { piece: 40 }, 'v sweet'],
  ['gajar-halwa', 'Gajar halwa', 'క్యారెట్ హల్వా', 'गाजर का हलवा', 'halwa gajar halwa carrot halwa', 222, 4, 28, 10.5, 2, 'katori', { katori: 100 }, 'v vrat sweet'],
  ['kaju-katli', 'Kaju katli', 'కాజు కట్లీ', 'काजू कतली', 'kaju katli kaju barfi', 443, 9, 50, 23, 1.5, 'piece', { piece: 15 }, 'v sweet'],
  ['sweet-pongal', 'Sweet pongal (chakkara pongali)', 'చక్కర పొంగలి', 'मीठा पोंगल', 'sweet pongal chakkara pongali sakkarai pongal', 224, 3.5, 38, 6.5, 1, 'katori', { katori: 150 }, 'v s sweet'],

  // Fruit
  ['banana', 'Banana', 'అరటిపండు', 'केला', 'banana arati pandu kela', 89, 1.1, 23, 0.3, 2.6, 'piece', { piece: 100 }, 'v vrat fruit'],
  ['apple', 'Apple', 'యాపిల్', 'सेब', 'apple seb', 52, 0.3, 14, 0.2, 2.4, 'piece', { piece: 160 }, 'v vrat fruit'],
  ['mango', 'Mango', 'మామిడిపండు', 'आम', 'mango mamidi pandu aam', 60, 0.8, 15, 0.4, 1.6, 'piece', { piece: 200, katori: 150 }, 'v vrat fruit'],
  ['papaya', 'Papaya', 'బొప్పాయి', 'पपीता', 'papaya boppayi papita', 43, 0.5, 11, 0.3, 1.7, 'katori', { katori: 150 }, 'v vrat fruit'],
  ['guava', 'Guava', 'జామపండు', 'अमरूद', 'guava jama pandu amrud', 68, 2.6, 14, 1, 5.4, 'piece', { piece: 150 }, 'v vrat fruit'],
  ['orange', 'Orange / mosambi', 'బత్తాయి', 'संतरा', 'orange mosambi battayi santra kamala', 47, 0.9, 12, 0.1, 2.4, 'piece', { piece: 150 }, 'v vrat fruit'],
  ['watermelon', 'Watermelon', 'పుచ్చకాయ', 'तरबूज', 'watermelon puchakaya tarbooj', 30, 0.6, 7.6, 0.2, 0.4, 'katori', { katori: 150 }, 'v vrat fruit'],
  ['grapes', 'Grapes', 'ద్రాక్ష', 'अंगूर', 'grapes draksha angoor', 69, 0.7, 18, 0.2, 0.9, 'katori', { katori: 100 }, 'v vrat fruit'],
  ['pomegranate', 'Pomegranate', 'దానిమ్మ', 'अनार', 'pomegranate danimma anar', 83, 1.7, 19, 1.2, 4, 'katori', { katori: 100 }, 'v vrat fruit'],
  ['sapota', 'Sapota / chikoo', 'సపోటా', 'चीकू', 'sapota chikoo chiku', 83, 0.4, 20, 1.1, 5.3, 'piece', { piece: 100 }, 'v vrat fruit'],
  ['fruit-chaat', 'Fruit chaat', 'ఫ్రూట్ చాట్', 'फ्रूट चाट', 'fruit chaat fruit salad', 69, 0.8, 17, 0.3, 2.5, 'katori', { katori: 150 }, 'v vrat fruit'],
  ['dates', 'Dates', 'ఖర్జూరం', 'खजूर', 'dates kharjuram khajoor', 282, 2.5, 75, 0.4, 8, 'piece', { piece: 8 }, 'v vrat fruit'],
  ['almonds', 'Almonds', 'బాదం', 'बादाम', 'almonds badam', 579, 21, 22, 50, 12.5, 'piece', { piece: 1.2, handful: 25 }, 'v vrat snack protein'],

  // Add-ons
  ['ghee', 'Ghee', 'నెయ్యి', 'घी', 'ghee neyyi', 900, 0, 0, 100, 0, 'tsp', { tsp: 5, tbsp: 14 }, 'v vrat'],
  ['oil', 'Cooking oil', 'నూనె', 'तेल', 'oil nune tel', 884, 0, 0, 100, 0, 'tsp', { tsp: 5, tbsp: 14 }, 'v'],
  ['sugar', 'Sugar', 'చక్కెర', 'चीनी', 'sugar chakkera cheeni shakkar', 387, 0, 100, 0, 0, 'tsp', { tsp: 5 }, 'v vrat'],
  ['jaggery', 'Jaggery', 'బెల్లం', 'गुड़', 'jaggery bellam gud', 383, 0.4, 95, 0.1, 0, 'tsp', { tsp: 7 }, 'v vrat'],
  ['honey', 'Honey', 'తేనె', 'शहद', 'honey tene shahad', 304, 0.3, 82, 0, 0.2, 'tsp', { tsp: 7 }, 'v vrat'],
];

// Household units shared by all foods (grams or ml as eaten). A food's own table overrides these.
export const UNITS = {
  g: 1, katori: 150, plate: 250, piece: 50, slice: 25, glass: 250, cup: 150,
  tbsp: 15, tsp: 5, handful: 30, scoop: 30,
};

export const FOODS = ROWS.map(([id, en, te, hi, aliases, kcal, p, c, f, fib, unit, units, tags]) => Object.freeze({
  id, names: Object.freeze({ en, te, hi, ta: TA[id]?.[0] || en }),
  aliases: [...aliases.split(' '), ...(TA[id]?.[1] ? TA[id][1].split(' ') : [])],
  per100: Object.freeze({ kcal, p, c, f, fib }), unit, units: Object.freeze({ g: 1, ...units }),
  tags: tags.split(' '), src: 'est',
}));

export const BY_ID = new Map(FOODS.map((f) => [f.id, f]));

/** Grams for `qty` of `unit` of `food`; unknown units fall back to the shared table, then to the food's default unit. */
export function gramsFor(food, qty, unit) {
  const u = food.units[unit] ?? UNITS[unit] ?? food.units[food.unit] ?? UNITS[food.unit] ?? 100;
  return Math.max(0, qty) * u;
}
