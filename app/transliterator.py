"""Offline Romanized English-script to Indian script (Hindi / Gujarati) transliterator."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass

SUPPORTED_LANGUAGES: dict[str, dict[str, str | bool]] = {
    "hi": {
        "name": "Hindi",
        "native_name": "हिन्दी",
        "script_name": "Devanagari",
        "speech_lang": "hi-IN",
        "purna_viram": True,
    },
    "gu": {
        "name": "Gujarati",
        "native_name": "ગુજરાતી",
        "script_name": "Gujarati",
        "speech_lang": "gu-IN",
        "purna_viram": False,
    },
}

_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_])[#@][A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*|[A-Za-z]+|[^A-Za-z#@]+|[#@]"
)

# Abbreviations whose trailing period should remain a dot rather than Hindi purna viram (।).
_ABBREVIATIONS = {
    "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st", "vs", "rs",
    "no", "vol", "jan", "feb", "mar", "apr", "aug", "sept", "sep", "oct", "nov", "dec",
}

# Curated Hinglish dictionary for irregular spellings, retroflex consonants, nukta, and nasalization.
_HINGLISH_WORDS: dict[str, str] = {
    # Pronouns & possessives
    "main": "मैं",
    "mai": "मैं",
    "mein": "में",
    "hum": "हम",
    "ham": "हम",
    "tum": "तुम",
    "aap": "आप",
    "tu": "तू",
    "yeh": "यह",
    "ye": "ये",
    "woh": "वह",
    "wo": "वो",
    "is": "इस",
    "us": "उस",
    "in": "इन",
    "un": "उन",
    "mera": "मेरा",
    "meri": "मेरी",
    "mere": "मेरे",
    "tera": "तेरा",
    "teri": "तेरी",
    "tere": "तेरे",
    "hamara": "हमारा",
    "humara": "हमारा",
    "hamari": "हमारी",
    "hamare": "हमारे",
    "tumhara": "तुम्हारा",
    "tumhari": "तुम्हारी",
    "tumhare": "तुम्हारे",
    "aapka": "आपका",
    "aapki": "आपकी",
    "aapke": "आपके",
    "iska": "इसका",
    "iski": "इसकी",
    "iske": "इसके",
    "isko": "इसको",
    "uska": "उसका",
    "uski": "उसकी",
    "uske": "उसके",
    "usko": "उसको",
    "inka": "इनका",
    "inki": "इनकी",
    "inke": "इनके",
    "inko": "इनको",
    "unka": "उनका",
    "unki": "उनकी",
    "unke": "उनके",
    "unko": "उनको",
    "kiska": "किसका",
    "kiski": "किसकी",
    "kiske": "किसके",
    "kisko": "किसको",
    "jiska": "जिसका",
    "jiski": "जिसकी",
    "jiske": "जिसके",
    "apna": "अपना",
    "apni": "अपनी",
    "apne": "अपने",
    "mujhe": "मुझे",
    "mujhko": "मुझको",
    "tujhe": "तुझे",
    "tumhe": "तुम्हें",
    "tumhein": "तुम्हें",
    "aapko": "आपको",
    "hame": "हमें",
    "hamein": "हमें",
    "humein": "हमें",
    "unhe": "उन्हें",
    "unhein": "उन्हें",
    "inhe": "इन्हें",
    "inhein": "इन्हें",
    "ise": "इसे",
    "use": "उसे",
    "kisi": "किसी",
    "jise": "जिसे",
    "khud": "ख़ुद",
    "swayam": "स्वयं",

    # Auxiliaries, postpositions, conjunctions, adverbs, question words
    "hai": "है",
    "hain": "हैं",
    "hoon": "हूँ",
    "hun": "हूँ",
    "hu": "हूँ",
    "ho": "हो",
    "tha": "था",
    "thi": "थी",
    "the": "थे",
    "thee": "थी",
    "hoga": "होगा",
    "hogi": "होगी",
    "honge": "होंगे",
    "ka": "का",
    "ki": "की",
    "ke": "के",
    "ko": "को",
    "se": "से",
    "pe": "पे",
    "par": "पर",
    "tak": "तक",
    "liye": "लिए",
    "saath": "साथ",
    "sath": "साथ",
    "paas": "पास",
    "pas": "पास",
    "bin": "बिन",
    "bina": "बिना",
    "aur": "और",
    "ya": "या",
    "lekin": "लेकिन",
    "magar": "मगर",
    "kyunki": "क्योंकि",
    "kyuki": "क्योंकि",
    "kyonki": "क्योंकि",
    "jabki": "जबकि",
    "halanki": "हालांकि",
    "agar": "अगर",
    "toh": "तो",
    "to": "तो",
    "bhi": "भी",
    "hi": "ही",
    "phir": "फिर",
    "fir": "फिर",
    "tab": "तब",
    "jab": "जब",
    "ab": "अब",
    "abhi": "अभी",
    "kab": "कब",
    "kabhi": "कभी",
    "kya": "क्या",
    "kyun": "क्यों",
    "kyu": "क्यों",
    "kyon": "क्यों",
    "kaise": "कैसे",
    "kaisa": "कैसा",
    "kaisi": "कैसी",
    "kaun": "कौन",
    "kon": "कौन",
    "kahan": "कहाँ",
    "kahaan": "कहाँ",
    "kidhar": "किधर",
    "kitna": "कितना",
    "kitni": "कितनी",
    "kitne": "कितने",
    "yahan": "यहाँ",
    "yahaan": "यहाँ",
    "wahan": "वहाँ",
    "wahaan": "वहाँ",
    "vahan": "वहाँ",
    "jahan": "जहाँ",
    "jahaan": "जहाँ",
    "idhar": "इधर",
    "udhar": "उधर",
    "nahi": "नहीं",
    "nahin": "नहीं",
    "nhi": "नहीं",
    "na": "ना",
    "mat": "मत",
    "haan": "हाँ",
    "han": "हाँ",
    "hanji": "हाँजी",
    "haanji": "हाँजी",
    "ji": "जी",
    "ai": "ऐ",
    "bahut": "बहुत",
    "bohot": "बहुत",
    "bhaut": "बहुत",
    "zyada": "ज़्यादा",
    "jyada": "ज़्यादा",
    "kam": "कम",
    "thoda": "थोड़ा",
    "thodi": "थोड़ी",
    "thode": "थोड़े",
    "sab": "सब",
    "sabhi": "सभी",
    "kuch": "कुछ",
    "kuchh": "कुछ",
    "koi": "कोई",
    "sirf": "सिर्फ़",
    "bas": "बस",
    "bilkul": "बिल्कुल",
    "ekdam": "एकदम",
    "zaroor": "ज़रूर",
    "jarur": "ज़रूर",
    "shayad": "शायद",

    # Common adjectives, verbs, nouns (especially retroflex / nukta / irregular)
    "achha": "अच्छा",
    "accha": "अच्छा",
    "acha": "अच्छा",
    "acchi": "अच्छी",
    "achhi": "अच्छी",
    "achhe": "अच्छे",
    "acche": "अच्छे",
    "theek": "ठीक",
    "thik": "ठीक",
    "bada": "बड़ा",
    "badi": "बड़ी",
    "bade": "बड़े",
    "chhota": "छोटा",
    "chota": "छोटा",
    "chhoti": "छोटी",
    "choti": "छोटी",
    "chhote": "छोटे",
    "chote": "छोटे",
    "thanda": "ठंडा",
    "thandi": "ठंडी",
    "thande": "ठंडे",
    "meetha": "मीठा",
    "meethi": "मीठी",
    "meethe": "मीठे",
    "jhooth": "झूठ",
    "jhoot": "झूठ",
    "jhootha": "झूठा",
    "toota": "टूटा",
    "tooti": "टूटी",
    "baith": "बैठ",
    "baitho": "बैठो",
    "baitha": "बैठा",
    "baithi": "बैठी",
    "baithe": "बैठे",
    "baithna": "बैठना",
    "uth": "उठ",
    "utho": "उठो",
    "utha": "उठा",
    "uthi": "उठी",
    "uthna": "उठना",
    "padh": "पढ़",
    "padho": "पढ़ो",
    "padha": "पढ़ा",
    "padhi": "पढ़ी",
    "padhna": "पढ़ना",
    "padhai": "पढ़ाई",
    "badh": "बढ़",
    "badho": "बढ़ो",
    "badhna": "बढ़ना",
    "ladka": "लड़का",
    "ladki": "लड़की",
    "ladke": "लड़के",
    "ladai": "लड़ाई",
    "gadi": "गाड़ी",
    "gaadi": "गाड़ी",
    "sadi": "साड़ी",
    "saadi": "साड़ी",
    "ghadi": "घड़ी",
    "chidiya": "चिड़िया",
    "ped": "पेड़",
    "bheed": "भीड़",
    "mod": "मोड़",
    "daud": "दौड़",
    "chhod": "छोड़",
    "chhodo": "छोड़ो",
    "tod": "तोड़",
    "jod": "जोड़",
    "dar": "डर",
    "darr": "डर",
    "darna": "डरना",
    "dabba": "डब्बा",
    "rehta": "रहता",
    "rehti": "रहती",
    "rehte": "रहते",
    "rehna": "रहना",
    "kehta": "कहता",
    "kehti": "कहती",
    "kehte": "कहते",
    "kehna": "कहना",
    "pehle": "पहले",
    "pahle": "पहले",
    "pehla": "पहला",
    "pehli": "पहली",
    "behen": "बहन",
    "bahan": "बहन",
    "shehar": "शहर",
    "shahar": "शहर",
    "mehnat": "मेहनत",
    "mehmaan": "मेहमान",
    "meherbani": "मेहरबानी",
    "behtar": "बेहतर",
    "behtareen": "बेहतरीन",
    "chehra": "चेहरा",
    "pehchan": "पहचान",
    "chahiye": "चाहिए",
    "chaiye": "चाहिए",
    "chai": "चाय",
    "paani": "पानी",
    "pani": "पानी",
    "roti": "रोटी",
    "beta": "बेटा",
    "beti": "बेटी",
    "maa": "माँ",
    "ma": "माँ",
    "namaste": "नमस्ते",
    "namaskar": "नमस्कार",
    "pranam": "प्रणाम",
    "dhanyavaad": "धन्यवाद",
    "dhanyawad": "धन्यवाद",
    "shukriya": "शुक्रिया",
    "kripaya": "कृपया",
    "maaf": "माफ़",
    "shubh": "शुभ",
    "jai": "जय",
    "bharat": "भारत",
    "bhaarat": "भारत",
    "hindi": "हिंदी",
    "hinglish": "हिंग्लिश",
    "hindustan": "हिन्दुस्तान",
    "dilli": "दिल्ली",
    "delhi": "दिल्ली",
    "mumbai": "मुंबई",
    "jaipur": "जयपुर",
    "lucknow": "लखनऊ",
    "zindagi": "ज़िंदगी",
    "waqt": "वक़्त",
    "vaqt": "वक़्त",
    "duniya": "दुनिया",
    "pyar": "प्यार",
    "pyaar": "प्यार",
    "dil": "दिल",
    "dost": "दोस्त",
    "ghar": "घर",
    "naam": "नाम",
    "kaam": "काम",
    "subah": "सुबह",
    "shaam": "शाम",
    "sham": "शाम",
    "raat": "रात",
    "din": "दिन",
    "aaj": "आज",
    "kal": "कल",
    "mausam": "मौसम",
    "barish": "बारिश",
    "badal": "बादल",
    "baadal": "बादल",
    "chaandni": "चाँदनी",
    "tara": "तारा",
    "sitare": "सितारे",
    "zameen": "ज़मीन",
    "aasmaan": "आसमान",
    "asman": "आसमान",
    "aankh": "आँख",
    "aankhen": "आँखें",
    "aankhon": "आँखों",
    "chaand": "चाँद",
    "chand": "चाँद",
    "paanch": "पाँच",
    "panch": "पाँच",
    "gaaon": "गाँव",
    "gaon": "गाँव",
    "daant": "दाँत",
    "haath": "हाथ",
    "hath": "हाथ",
    "shuru": "शुरू",
    "shuruat": "शुरुआत",
    "shanti": "शांति",
    "chinta": "चिंता",
    "pasand": "पसंद",
    "sandesh": "संदेश",
    "bandar": "बंदर",
    "intezar": "इंतज़ार",
    "intezaar": "इंतज़ार",
    "insaan": "इंसान",
    "insan": "इंसान",
    "sansar": "संसार",
    "sansaar": "संसार",
    "bhagwan": "भगवान",
    "ishwar": "ईश्वर",
    "krishna": "कृष्ण",
    "ram": "राम",
    "rahul": "राहुल",
    "raja": "राजा",
    "rani": "रानी",
    "raju": "राजू",
    "rajesh": "राजेश",
    "rakesh": "राकेश",
    "radha": "राधा",
    "sita": "सीता",
    "geeta": "गीता",
    "kajal": "काजल",
    "sagar": "सागर",
    "akash": "आकाश",
    "aarti": "आरती",
    "manav": "मानव",
    "sharma": "शर्मा",
    "verma": "वर्मा",
    "gupta": "गुप्ता",
    "kapoor": "कपूर",
    "shri": "श्री",
    "shree": "श्री",
    "gyan": "ज्ञान",
    "vigyan": "विज्ञान",
    "vidya": "विद्या",
    "mitra": "मित्र",
    "putra": "पुत्र",
    "chandra": "चन्द्र",
    "indra": "इन्द्र",
    "patra": "पत्र",
    "chitra": "चित्र",
    "kendra": "केन्द्र",
    "mantra": "मंत्र",
    "tantra": "तंत्र",
    "yantra": "यंत्र",
    "shastra": "शास्त्र",
    "satya": "सत्य",
    "nitya": "नित्य",
    "dharma": "धर्म",
    "dharm": "धर्म",
    "karma": "कर्म",
    "karm": "कर्म",
    "guru": "गुरु",
    "rishi": "ऋषि",
    "prithvi": "पृथ्वी",
    "amrit": "अमृत",
    "sanskrit": "संस्कृत",
    "peena": "पीना",
    "peete": "पीते",
    "peeta": "पीता",
    "peeti": "पीती",
    "jeena": "जीना",
    "jeete": "जीते",
    "khushi": "ख़ुशी",
    "khush": "ख़ुश",
    "khamosh": "ख़ामोश",
    "khamoshi": "ख़ामोशी",
    "safar": "सफ़र",
    "kitab": "किताब",
    "kitaab": "किताब",
    "upar": "ऊपर",
    "neeche": "नीचे",
    "niche": "नीचे",
    "andar": "अंदर",
    "bahar": "बाहर",

    # Verbs & shorthand
    "gaya": "गया",
    "gayi": "गयी",
    "gai": "गई",
    "gaye": "गये",
    "hua": "हुआ",
    "hui": "हुई",
    "hue": "हुए",
    "diya": "दिया",
    "di": "दी",
    "dee": "दी",
    "li": "ली",
    "lee": "ली",
    "liya": "लिया",
    "kiya": "किया",
    "kiye": "किये",
    "raha": "रहा",
    "rahi": "रही",
    "rahe": "रहे",
    "rha": "रहा",
    "rhi": "रही",
    "rhe": "रहे",
    "karta": "करता",
    "karti": "करती",
    "karte": "करते",
    "krta": "करता",
    "krti": "करती",
    "krte": "करते",
    "kar": "कर",
    "kr": "कर",
    "karo": "करो",
    "kro": "करो",
    "karna": "करना",
    "krna": "करना",
    "jana": "जाना",
    "aana": "आना",
    "khana": "खाना",
    "dena": "देना",
    "lena": "लेना",
    "dekhna": "देखना",
    "sunna": "सुनना",
    "bolna": "बोलना",
    "samajhna": "समझना",
    "samajh": "समझ",
    "batao": "बताओ",
    "bata": "बता",
    "dekho": "देखो",
    "suno": "सुनो",
    "bolo": "बोलो",
    "chalo": "चलो",
    "aao": "आओ",
    "jao": "जाओ",
    "socho": "सोचो",
    "likho": "लिखो",
    "likhna": "लिखना",
    "milna": "मिलना",
    "milte": "मिलते",
    "mila": "मिला",
    "mili": "मिली",
    "mile": "मिले",
    "sakta": "सकता",
    "sakti": "सकती",
    "sakte": "सकते",
    "chuka": "चुका",
    "chuki": "चुकी",
    "chuke": "चुके",
    "jayega": "जायेगा",
    "jayegi": "जायेगी",
    "jayenge": "जायेंगे",
    "aayega": "आयेगा",
    "aayegi": "आयेगी",
    "aayenge": "आयेंगे",
    "karega": "करेगा",
    "karegi": "करेगी",
    "karenge": "करेंगे",

    # Numbers
    "ek": "एक",
    "do": "दो",
    "teen": "तीन",
    "char": "चार",
    "chaar": "चार",
    "chhe": "छह",
    "saat": "सात",
    "sat": "सात",
    "aath": "आठ",
    "nau": "नौ",
    "das": "दस",
    "sau": "सौ",
    "hazaar": "हज़ार",
    "hazar": "हज़ार",
    "lakh": "लाख",
    "crore": "करोड़",

    # Common loanwords / chat terms
    "school": "स्कूल",
    "college": "कॉलेज",
    "office": "ऑफ़िस",
    "phone": "फ़ोन",
    "mobile": "मोबाइल",
    "doctor": "डॉक्टर",
    "dr": "डॉ",
    "mr": "मि",
    "mrs": "श्रीमती",
    "sir": "सर",
    "madam": "मैडम",
    "please": "प्लीज़",
    "hello": "हेलो",
    "bye": "बाय",
    "ok": "ओके",
    "okay": "ओके",
    "sorry": "सॉरी",
    "thank": "थैंक",
    "thanks": "थैंक्स",
    "welcome": "वेलकम",
    "good": "गुड",
    "morning": "मॉर्निंग",
    "night": "नाइट",
    "time": "टाइम",
    "train": "ट्रेन",
    "ticket": "टिकट",
    "station": "स्टेशन",
    "hotel": "होटल",
    "car": "कार",
    "auto": "ऑटो",
    "metro": "मेट्रो",
    "coffee": "कॉफ़ी",
}

_GUJARATI_WORDS: dict[str, str] = {
    # Pronouns & possessives
    "hu": "હું",
    "hun": "હું",
    "hoon": "હું",
    "tame": "તમે",
    "tu": "તું",
    "ame": "અમે",
    "hum": "હમ",
    "aap": "આપ",
    "aapne": "આપણે",
    "aapno": "આપણો",
    "aapni": "આપણી",
    "aapnu": "આપણું",
    "maru": "મારું",
    "mari": "મારી",
    "maro": "મારો",
    "mare": "મારે",
    "mane": "મને",
    "tamaru": "તમારું",
    "tamari": "તમારી",
    "tamaro": "તમારો",
    "tamare": "તમારે",
    "tamne": "તમને",
    "amne": "અમને",
    "tenu": "તેનું",
    "teni": "તેની",
    "teno": "તેનો",
    "te": "તે",
    "aa": "આ",
    "e": "એ",

    # Auxiliaries, question words, conjunctions, adverbs
    "che": "છે",
    "chhe": "છે",
    "cho": "છો",
    "chho": "છો",
    "chu": "છું",
    "chhu": "છું",
    "chiye": "છીએ",
    "chhiye": "છીએ",
    "hato": "હતો",
    "hati": "હતી",
    "hatu": "હતું",
    "hata": "હતા",
    "hase": "હશે",
    "hashe": "હશે",
    "hoy": "હોય",
    "thay": "થાય",
    "thayu": "થયું",
    "su": "શું",
    "shu": "શું",
    "shun": "શું",
    "kem": "કેમ",
    "kevu": "કેવું",
    "kevi": "કેવી",
    "kevo": "કેવો",
    "kya": "ક્યાં",
    "kyan": "ક્યાં",
    "kyare": "ક્યારે",
    "kon": "કોણ",
    "kaun": "કોણ",
    "kone": "કોને",
    "ketlu": "કેટલું",
    "ketla": "કેટલા",
    "ketli": "કેટલી",
    "ane": "અને",
    "pan": "પણ",
    "etle": "એટલે",
    "mate": "માટે",
    "sathe": "સાથે",
    "saathe": "સાથે",
    "pachhi": "પછી",
    "pachi": "પછી",
    "pahela": "પહેલા",
    "pehela": "પહેલા",
    "ma": "માં",
    "maa": "માઁ",
    "par": "પર",
    "thi": "થી",
    "ne": "ને",
    "no": "નો",
    "ni": "ની",
    "nu": "નું",
    "na": "ના",
    "ha": "હા",
    "haa": "હા",
    "nahi": "નહીં",
    "nahin": "નહીં",
    "nai": "નહીં",
    "ji": "જી",

    # Common adjectives, verbs, nouns, greetings
    "majama": "મજામાં",
    "maja": "મજા",
    "saras": "સરસ",
    "saru": "સારું",
    "sari": "સારી",
    "saro": "સારો",
    "kharu": "ખરું",
    "khotu": "ખોટું",
    "badhu": "બધું",
    "thodu": "થોડું",
    "ghanu": "ઘણું",
    "bahu": "બહુ",
    "motu": "મોટું",
    "mota": "મોટા",
    "moti": "મોટી",
    "nanu": "નાનું",
    "nana": "નાના",
    "nani": "નાની",
    "navu": "નવું",
    "junu": "જૂનું",
    "aavu": "આવું",
    "tevu": "તેવું",
    "jevu": "જેવું",
    "aaje": "આજે",
    "aaj": "આજ",
    "kaale": "કાલે",
    "kal": "કલ",
    "savar": "સવાર",
    "savare": "સવારે",
    "bapor": "બપોર",
    "bapore": "બપોરે",
    "saanj": "સાંજ",
    "saanje": "સાંજે",
    "raat": "રાત",
    "raatre": "રાત્રે",
    "divas": "દિવસ",
    "aavo": "આવો",
    "aavjo": "આવજો",
    "jao": "જાઓ",
    "javo": "જાઓ",
    "beso": "બેસો",
    "bolo": "બોલો",
    "khao": "ખાઓ",
    "pivo": "પીવો",
    "juo": "જુઓ",
    "sambhlo": "સાંભળો",
    "samjho": "સમજો",
    "lakho": "લખો",
    "vancho": "વાંચો",
    "karo": "કરો",
    "karu": "કરું",
    "kare": "કરે",
    "karse": "કરશે",
    "karshe": "કરશે",
    "rahu": "રહું",
    "rahe": "રહે",
    "piye": "પીએ",
    "aavyo": "આવ્યો",
    "aavi": "આવી",
    "aavyu": "આવ્યું",
    "gayo": "ગયો",
    "gayi": "ગઈ",
    "gayu": "ગયું",
    "aabhar": "આભાર",
    "dhanyavaad": "ધન્યવાદ",
    "dhanyawad": "ધન્યવાદ",
    "namaste": "નમસ્તે",
    "namaskar": "નમસ્કાર",
    "shubh": "શુભ",
    "prabhat": "પ્રભાત",
    "jai": "જય",
    "krupa": "કૃપા",
    "prarthana": "પ્રાર્થના",
    "naam": "નામ",
    "gaam": "ગામ",
    "gam": "ગામ",
    "ghar": "ઘર",
    "ghare": "ઘરે",
    "paani": "પાણી",
    "pani": "પાણી",
    "cha": "ચા",
    "chai": "ચાય",
    "bhojan": "ભોજન",
    "khabar": "ખબર",
    "vaat": "વાત",
    "kaam": "કામ",
    "dost": "દોસ્ત",
    "bhai": "ભાઈ",
    "bahen": "બહેન",
    "ben": "બેન",
    "mitra": "મિત્ર",
    "prem": "પ્રેમ",
    "khushi": "ખુશી",
    "anand": "આનંદ",
    "shanti": "શાંતિ",
    "sukh": "સુખ",
    "dukh": "દુઃખ",
    "jivan": "જીવન",
    "samay": "સમય",
    "shaala": "શાળા",
    "bhasha": "ભાષા",
    "vidya": "વિદ્યા",
    "gyan": "જ્ઞાન",
    "mausam": "મોસમ",
    "varasad": "વરસાદ",
    "varsad": "વરસાદ",
    "gujarat": "ગુજરાત",
    "gujarati": "ગુજરાતી",
    "bharat": "ભારત",
    "surat": "સુરત",
    "ahmedabad": "અમદાવાદ",
    "amdavad": "અમદાવાદ",
    "vadodara": "વડોદરા",
    "rajkot": "રાજકોટ",
    "gandhinagar": "ગાંધીનગર",
    "diwali": "દિવાળી",
    "holi": "હોળી",
    "navratri": "નવરાત્રી",
    "garba": "ગરબા",
    "dandiya": "દાંડિયા",
    "krishna": "કૃષ્ણ",
    "ram": "રામ",
    "rahul": "રાહુલ",
    "shri": "શ્રી",
    "shree": "શ્રી",
    "dr": "ડૉ",
    "mr": "મિ",
    "mrs": "શ્રીમતી",
}

_MULTI_CONSONANTS: list[tuple[str, str]] = [
    ("chh", "छ"),
    ("ksh", "क्ष"),
    ("shh", "ष"),
    ("dny", "ज्ञ"),
    ("kh", "ख"),
    ("gh", "घ"),
    ("ch", "च"),
    ("jh", "झ"),
    ("th", "थ"),
    ("dh", "ध"),
    ("ph", "फ"),
    ("bh", "भ"),
    ("sh", "श"),
    ("rh", "ढ़"),
    ("zh", "ज़"),
    ("ck", "क"),
]

_SINGLE_CONSONANTS: dict[str, str] = {
    "b": "ब",
    "d": "द",
    "f": "फ़",
    "g": "ग",
    "h": "ह",
    "j": "ज",
    "k": "क",
    "l": "ल",
    "m": "म",
    "n": "न",
    "p": "प",
    "q": "क़",
    "r": "र",
    "s": "स",
    "t": "त",
    "v": "व",
    "w": "व",
    "y": "य",
    "z": "ज़",
}

_VOWEL_CHARS = set("aeiou")
_ANUSVARA_NEXT = set("kgcj")


@dataclass(frozen=True)
class TransliterationResult:
    """Structured result returned by the Roman-to-script transliterator."""

    source: str
    hindi: str
    converted: str
    language: str
    duration_ms: float


def _match_consonant(word: str, index: int) -> tuple[str, int]:
    """Match the longest consonant token at ``word[index:]``."""
    for token, dev in _MULTI_CONSONANTS:
        if word.startswith(token, index):
            return dev, index + len(token)

    ch = word[index]
    if ch == "c":
        next_ch = word[index + 1] if index + 1 < len(word) else ""
        return ("स" if next_ch in ("e", "i", "y") else "क"), index + 1
    if ch == "x":
        return ("ज़" if index == 0 else "क्स"), index + 1

    return _SINGLE_CONSONANTS.get(ch, ch), index + 1


def _phonetic_word_to_devanagari(word: str) -> str:
    """Convert a single lowercase Romanized Hindi word to Devanagari phonetically."""
    w = word.lower()
    n = len(w)
    if n == 0:
        return ""

    out: list[str] = []
    i = 0
    prev_ended_with_vowel = False

    while i < n:
        ch = w[i]

        # Standalone vowel (at word start or directly following another vowel).
        if ch in _VOWEL_CHARS:
            if w.startswith("aa", i):
                out.append("आ")
                i += 2
            elif w.startswith("ai", i):
                out.append("ऐ")
                i += 2
            elif w.startswith("au", i) or w.startswith("ou", i):
                out.append("औ")
                i += 2
            elif w.startswith("ee", i) or w.startswith("ii", i):
                out.append("ई")
                i += 2
            elif w.startswith("oo", i) or w.startswith("uu", i):
                out.append("ऊ")
                i += 2
            elif ch == "a":
                out.append("अ")
                i += 1
            elif ch == "e":
                out.append("ए")
                i += 1
            elif ch == "i":
                out.append("ई" if i + 1 == n else "इ")
                i += 1
            elif ch == "o":
                out.append("ओ")
                i += 1
            else:  # "u"
                out.append("ऊ" if (i + 1 == n and i > 0) else "उ")
                i += 1
            prev_ended_with_vowel = True
            continue

        # Nasal assimilation: 'n' before velar/palatal stops, 'm' before labial stops.
        if prev_ended_with_vowel and i + 1 < n:
            next_ch = w[i + 1]
            if ch == "n" and next_ch in _ANUSVARA_NEXT:
                out.append("ं")
                i += 1
                prev_ended_with_vowel = False
                continue
            if ch == "m" and next_ch in ("b", "p"):
                out.append("ं")
                i += 1
                prev_ended_with_vowel = False
                continue

        cons, i = _match_consonant(w, i)

        # End of word right after a consonant.
        if i >= n:
            out.append(cons)
            prev_ended_with_vowel = False
            continue

        # Consonant followed by a vowel / vowel-ending.
        if w[i] in _VOWEL_CHARS:
            if w[i:] == "ahat" and i >= 2:
                out.append(cons + "ाहट")
                break
            if w[i:] in ("awat", "avat") and i >= 2:
                out.append(cons + "ावट")
                break
            if w[i:] == "en":
                out.append(cons + "ें")
                i += 2
                prev_ended_with_vowel = False
            elif w[i:] == "on":
                out.append(cons + "ों")
                i += 2
                prev_ended_with_vowel = False
            elif w[i:] == "ai":
                out.append(cons + "ाई")
                i += 2
                prev_ended_with_vowel = True
            elif w.startswith("aa", i):
                out.append(cons + "ा")
                i += 2
                prev_ended_with_vowel = True
            elif w.startswith("ai", i):
                out.append(cons + "ै")
                i += 2
                prev_ended_with_vowel = True
            elif w.startswith("au", i) or w.startswith("ou", i):
                out.append(cons + "ौ")
                i += 2
                prev_ended_with_vowel = True
            elif w.startswith("ee", i) or w.startswith("ii", i):
                out.append(cons + "ी")
                i += 2
                prev_ended_with_vowel = True
            elif w.startswith("oo", i) or w.startswith("uu", i):
                out.append(cons + "ू")
                i += 2
                prev_ended_with_vowel = True
            elif w[i] == "a":
                if i + 1 == n or w[i + 1] in ("o", "e"):
                    out.append(cons + "ा")
                else:
                    out.append(cons)
                i += 1
                prev_ended_with_vowel = True
            elif w[i] == "i":
                out.append(cons + ("ी" if i + 1 == n else "ि"))
                i += 1
                prev_ended_with_vowel = True
            elif w[i] == "u":
                out.append(cons + ("ू" if i + 1 == n else "ु"))
                i += 1
                prev_ended_with_vowel = True
            elif w[i] == "e":
                out.append(cons + "े")
                i += 1
                prev_ended_with_vowel = True
            else:  # "o"
                out.append(cons + "ो")
                i += 1
                prev_ended_with_vowel = True
            continue

        # Consonant followed directly by another consonant -> conjunct via virama.
        out.append(cons + "्")
        prev_ended_with_vowel = False

    return "".join(out)


def _devanagari_to_gujarati(text: str) -> str:
    """Map Devanagari characters to parallel Gujarati script characters without nukta."""
    out: list[str] = []
    for ch in text:
        if ch == "\u093c":  # Devanagari nukta (not normally used in Gujarati).
            continue
        code = ord(ch)
        if 0x0901 <= code <= 0x094D:
            out.append(chr(code + 0x0180))
        elif code == 0x0950:
            out.append("\u0ad0")  # ॐ -> ૐ
        elif code in (0x0964, 0x0965):
            out.append(".")
        elif 0x0966 <= code <= 0x096F:
            out.append(chr(code + 0x0180))
        elif code == 0x0972:
            out.append("\u0a8d")  # ॲ -> ઍ
        else:
            out.append(ch)
    return "".join(out)


def _validate_language(language: str) -> str:
    """Normalize and validate a target transliteration language code."""
    code = (language or "hi").strip().lower()
    if code not in SUPPORTED_LANGUAGES:
        supported = ", ".join(sorted(SUPPORTED_LANGUAGES))
        raise ValueError(f"Unsupported language '{language}'. Supported languages: {supported}.")
    return code


def word_to_script(word: str, language: str = "hi") -> str:
    """Convert a single English-script word into the target Indian script."""
    if not word:
        return ""
    if word.startswith(("#", "@")):
        return word

    lang = _validate_language(language)
    lowered = word.lower()

    if lang == "gu":
        if lowered in _GUJARATI_WORDS:
            return _GUJARATI_WORDS[lowered]
        dev = _HINGLISH_WORDS.get(lowered) or _phonetic_word_to_devanagari(lowered)
        return _devanagari_to_gujarati(dev)

    if lowered in _HINGLISH_WORDS:
        return _HINGLISH_WORDS[lowered]
    return _phonetic_word_to_devanagari(lowered)


def word_to_devanagari(word: str) -> str:
    """Convert a single English-script (Hinglish) word into Devanagari Hindi script."""
    return word_to_script(word, language="hi")


def roman_to_script(text: str, language: str = "hi") -> str:
    """Convert English-written text into Hindi or Gujarati script, preserving layout."""
    lang = _validate_language(language)
    if not text:
        return ""

    use_purna_viram = bool(SUPPORTED_LANGUAGES[lang]["purna_viram"])
    tokens = _TOKEN_RE.findall(text)
    out: list[str] = []
    prev_alpha: str | None = None

    for tok in tokens:
        if tok.startswith(("#", "@")):
            out.append(tok)
            prev_alpha = None
        elif tok[0].isascii() and tok[0].isalpha():
            out.append(word_to_script(tok, language=lang))
            prev_alpha = tok
        else:
            # Convert sentence-ending period into purna viram (।) for Hindi only,
            # while leaving abbreviations, numbers, decimals, and domains untouched.
            if (
                use_purna_viram
                and tok.startswith(".")
                and prev_alpha is not None
                and len(prev_alpha) >= 2
                and prev_alpha.lower() not in _ABBREVIATIONS
                and (len(tok) == 1 or tok[1].isspace())
            ):
                tok = "।" + tok[1:]
            out.append(tok)
            prev_alpha = None

    return "".join(out)


def roman_to_devanagari(text: str) -> str:
    """Convert English-written Hinglish text into Hindi Devanagari script, preserving layout."""
    return roman_to_script(text, language="hi")


def transliterate_hinglish(text: str, language: str = "hi") -> TransliterationResult:
    """Transliterate Romanized text into the target script with timing metadata."""
    lang = _validate_language(language)
    start = time.perf_counter()
    if not text or not text.strip():
        return TransliterationResult(
            source=text,
            hindi="",
            converted="",
            language=lang,
            duration_ms=0.0,
        )

    converted = roman_to_script(text, language=lang)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    return TransliterationResult(
        source=text,
        hindi=converted,
        converted=converted,
        language=lang,
        duration_ms=elapsed_ms,
    )
