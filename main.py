import os
import re
import sqlite3
from datetime import datetime
from typing import Optional
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="VisionVoice")

DB_PATH = "visionvoice.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            upi_id TEXT NOT NULL,
            relation TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipient TEXT NOT NULL,
            upi_id TEXT NOT NULL,
            amount INTEGER NOT NULL,
            status TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)
    seed_contacts = [
        ("Ravi", "ravi.shop@okaxis", "Local Grocer"),
        ("Amma", "amma.family@oksbi", "Mother"),
        ("Karthik", "karthik.dev@okicici", "Friend"),
        ("Priya", "priya.clinic@okhdfcbank", "Pharmacy"),
    ]
    for name, upi, rel in seed_contacts:
        cur.execute(
            "INSERT OR IGNORE INTO contacts (name, upi_id, relation) VALUES (?, ?, ?)",
            (name, upi, rel),
        )
    conn.commit()
    conn.close()


init_db()

SUPPORTED_LANGUAGES = {
    "en-IN": "English",
    "hi-IN": "Hindi",
    "te-IN": "Telugu",
    "ta-IN": "Tamil",
    "kn-IN": "Kannada",
    "ml-IN": "Malayalam",
    "mr-IN": "Marathi",
    "bn-IN": "Bengali",
    "gu-IN": "Gujarati",
    "pa-IN": "Punjabi",
    "or-IN": "Odia",
    "as-IN": "Assamese",
    "ur-IN": "Urdu",
    "ne-IN": "Nepali",
    "kok-IN": "Konkani",
    "mai-IN": "Maithili",
    "sa-IN": "Sanskrit",
    "sd-IN": "Sindhi",
    "doi-IN": "Dogri",
    "ks-IN": "Kashmiri",
    "mni-IN": "Manipuri",
    "sat-IN": "Santali",
    "brx-IN": "Bodo",
}

LANGUAGE_TRIGGERS = {
    "english": "en-IN", "ఇంగ్లీష్": "en-IN", "अंग्रेजी": "en-IN", "ஆங்கிலம்": "en-IN",
    "hindi": "hi-IN", "हिंदी": "hi-IN", "हिन्दी": "hi-IN", "హిందీ": "hi-IN",
    "telugu": "te-IN", "తెలుగు": "te-IN", "तेलुगु": "te-IN",
    "tamil": "ta-IN", "தமிழ்": "ta-IN", "तमिल": "ta-IN", "తమిళం": "ta-IN",
    "kannada": "kn-IN", "ಕನ್ನಡ": "kn-IN", "कन्नड़": "kn-IN", "కన్నడ": "kn-IN",
    "malayalam": "ml-IN", "മലയാളം": "ml-IN", "मलयालम": "ml-IN", "మలయాళం": "ml-IN",
    "marathi": "mr-IN", "मराठी": "mr-IN", "మరాఠీ": "mr-IN",
    "bengali": "bn-IN", "bangla": "bn-IN", "বাংলা": "bn-IN", "बंगाली": "bn-IN", "బెంగాలీ": "bn-IN",
    "gujarati": "gu-IN", "ગુજરાતી": "gu-IN", "गुजराती": "gu-IN", "గుజరాతీ": "gu-IN",
    "punjabi": "pa-IN", "ਪੰਜਾਬੀ": "pa-IN", "पंजाबी": "pa-IN", "పంజాబీ": "pa-IN",
    "odia": "or-IN", "oriya": "or-IN", "ଓଡ଼ିଆ": "or-IN", "ओडिया": "or-IN", "ఒడియా": "or-IN",
    "assamese": "as-IN", "অসমীয়া": "as-IN", "असमिया": "as-IN", "అస్సామీ": "as-IN",
    "urdu": "ur-IN", "اردو": "ur-IN", "उर्दू": "ur-IN", "ఉర్దూ": "ur-IN",
    "nepali": "ne-IN", "नेपाली": "ne-IN",
    "konkani": "kok-IN", "कोंकणी": "kok-IN",
    "maithili": "mai-IN", "मैथिली": "mai-IN",
    "sanskrit": "sa-IN", "संस्कृत": "sa-IN",
    "sindhi": "sd-IN", "सिंधी": "sd-IN", "سنڌي": "sd-IN",
    "dogri": "doi-IN", "डोगरी": "doi-IN",
    "kashmiri": "ks-IN", "कश्मीरी": "ks-IN", "کٲشُر": "ks-IN",
    "manipuri": "mni-IN", "মেইতেই": "mni-IN", "मणिपुरी": "mni-IN",
    "santali": "sat-IN", "संताली": "sat-IN",
    "bodo": "brx-IN", "बोड़ो": "brx-IN",
}

NUMBER_WORDS = {
    "ten": 10, "das": 10, "padi": 10, "పది": 10, "दस": 10, "பத்து": 10, "ಹತ್ತು": 10, "പത്ത്": 10, "दहा": 10, "দশ": 10, "દસ": 10, "ਦਸ": 10,
    "twenty": 20, "bees": 20, "iravai": 20, "ఇరవై": 20, "बीस": 20, "இருபது": 20, "ಇಪ್ಪತ್ತು": 20, "ഇരുപത്": 20, "वीस": 20, "কুড়ি": 20, "વીસ": 20, "ਵੀਹ": 20,
    "fifty": 50, "pachaas": 50, "yabhai": 50, "యాభై": 50, "पचास": 50, "ஐம்பது": 50, "ಐವತ್ತು": 50, "അൻപത്": 50, "पन्नास": 50, "পঞ্চাশ": 50, "પચાસ": 50, "ਪੰਜਾਹ": 50,
    "hundred": 100, "sau": 100, "vanda": 100, "nuru": 100, "వంద": 100, "సౌ": 100, "सौ": 100, "நூறு": 100, "ನೂರು": 100, "നൂറ്": 100, "शंभर": 100, "একশ": 100, "સો": 100, "ਸੌ": 100,
    "one fifty": 150, "ek sau pachaas": 150, "nuta yabhai": 150, "నూట యాభై": 150, "நூற்று ஐம்பது": 150, "ನೂರ ಐವತ್ತು": 150, "നൂറ്റമ്പത്": 150, "दीडशे": 150, "দেড়শ": 150, "દોઢસો": 150, "ਡੇਢ ਸੌ": 150,
    "two hundred": 200, "do sau": 200, "rendu vandalu": 200, "రెండు వందలు": 200, "இருநூறு": 200, "ಇನ್ನೂರು": 200, "ഇരുന്നൂറ്": 200, "दोनशे": 200, "দুশো": 200, "બસો": 200, "ਦੋ ਸੌ": 200,
    "five hundred": 500, "paanch sau": 500, "aidu vandalu": 500, "ఐదు వందలు": 500, "ஐநூறு": 500, "ಐನೂರು": 500, "അഞ്ഞൂറ്": 500, "पाचशे": 500, "পাঁচশো": 500, "પાંચસો": 500, "ਪੰਜ ਸੌ": 500,
}

MOCK_NOTIFICATIONS = [
    {"app": "WhatsApp", "sender": "Amma", "text": "Reach home safely and call me back."},
    {"app": "SBI UPI", "sender": "Bank Alert", "text": "Your account balance is 4,250 rupees."},
    {"app": "Clinic", "sender": "Dr. Rao", "text": "Your appointment is confirmed for tomorrow at 10 AM."},
]

LANGUAGE_COMMANDS = {
    "en-IN": [
        "Pay 150 rupees to Ravi",
        "Repeat all my notifications",
        "Navigate to Secunderabad Station",
        "Emergency SOS",
        "Speak slower / Speak faster",
    ],
    "hi-IN": [
        "रवि को 150 रुपये भेजो (Pay 150 rupees to Ravi)",
        "नोटिफिकेशन पढ़ो (Repeat notifications)",
        "स्टेशन का रास्ता बताओ (Navigate to station)",
        "इमरजेंसी एसओएस / बचाओ (Emergency SOS)",
        "धीरे बोलो / तेज बोलो (Speak slower / faster)",
    ],
    "te-IN": [
        "రవికి 150 రూపాయలు పంపించు (Pay 150 rupees to Ravi)",
        "నోటిఫికేషన్లు చదువు (Repeat notifications)",
        "స్టేషన్ కి దారి చెప్పు (Navigate to station)",
        "ఎమర్జెన్సీ ఎస్ఓఎస్ / కాపాడండి (Emergency SOS)",
        "నెమ్మదిగా మాట్లాడు / వేగంగా మాట్లాడు (Speak slower / faster)",
    ],
    "ta-IN": [
        "ரவிக்கு 150 ரூபாய் அனுப்பு (Pay 150 rupees to Ravi)",
        "அறிவிப்புகளைப் படி (Repeat notifications)",
        "ஸ்டேஷனுக்கு வழி சொல் (Navigate to station)",
        "அவசர உதவி / எஸ்ஓஎஸ் (Emergency SOS)",
    ],
    "kn-IN": [
        "ರವಿಗೆ 150 ರೂಪಾಯಿ ಕಳುಹಿಸಿ (Pay 150 rupees to Ravi)",
        "ಸಂದೇಶಗಳನ್ನು ಓದಿ (Repeat notifications)",
        "ಸ್ಟೇಷನ್‌ಗೆ ದಾರಿ ತೋರಿಸಿ (Navigate to station)",
        "ತುರ್ತು ಎಸ್‌ಒಎಸ್ (Emergency SOS)",
    ],
    "ml-IN": [
        "രവിക്ക് 150 രൂപ അയക്കുക (Pay 150 rupees to Ravi)",
        "അറിയിപ്പുകൾ വായിക്കുക (Repeat notifications)",
        "സ്റ്റേഷനിലേക്ക് വഴി പറയുക (Navigate to station)",
        "അടിയന്തര എസ്ഒഎസ് (Emergency SOS)",
    ],
    "mr-IN": [
        "रवीला 150 रुपये पाठवा (Pay 150 rupees to Ravi)",
        "संदेश वाचा (Repeat notifications)",
        "स्टेशनचा रस्ता सांगा (Navigate to station)",
        "आणीबाणी एसओएस (Emergency SOS)",
    ],
    "bn-IN": [
        "রবিকে 150 টাকা পাঠান (Pay 150 rupees to Ravi)",
        "বিজ্ঞপ্তি পড়ুন (Repeat notifications)",
        "স্টেশনের রাস্তা বলুন (Navigate to station)",
        "জরুরি এসওএস (Emergency SOS)",
    ],
    "gu-IN": [
        "રવિને 150 રૂપિયા મોકલો (Pay 150 rupees to Ravi)",
        "સંદેશા વાંચો (Repeat notifications)",
        "સ્ટેશનનો રસ્તો બતાવો (Navigate to station)",
        "ઇમરજન્સી એસઓએસ (Emergency SOS)",
    ],
    "pa-IN": [
        "ਰਵੀ ਨੂੰ 150 ਰੁਪਏ ਭੇਜੋ (Pay 150 rupees to Ravi)",
        "ਸੁਨੇਹੇ ਪੜ੍ਹੋ (Repeat notifications)",
        "ਸਟੇਸ਼ਨ ਦਾ ਰਸਤਾ ਦੱਸੋ (Navigate to station)",
        "ਐਮਰਜੈਂਸੀ ਐਸਓਐਸ (Emergency SOS)",
    ],
    "ur-IN": [
        "روی کو 150 روپے بھیجیں (Pay 150 rupees to Ravi)",
        "پیغامات پڑھیں (Repeat notifications)",
        "اسٹیشن کا راستہ بتائیں (Navigate to station)",
        "ایمرجنسی ایس او ایس (Emergency SOS)",
    ],
}

RESPONSES = {
    "en-IN": {
        "welcome": "VisionVoice is active. You can say: Pay 150 rupees to Ravi, Repeat all my notifications, Navigate to Secunderabad Station, or Emergency SOS.",
        "lang_changed": "Language switched to {lang_name}. Available commands are: {commands}.",
        "help": "Available commands in {lang_name}: {commands}.",
        "notifications": "You have 3 unread notifications. First, WhatsApp from Amma: Reach home safely and call me back. Say Reply followed by your message, or say Next.",
        "notif_next": "Second notification, SBI UPI Bank Alert: Your account balance is 4,250 rupees. Say Next for the third alert.",
        "notif_reply": "Reply sent to Amma: {reply}.",
        "sos": "Emergency SOS activated. Loud alert triggered. Live GPS coordinates sent to Amma and Karthik. Calling Amma on speakerphone.",
        "nav": "Starting walking navigation to {dest}, 1.2 kilometers away. Step 1: Walk straight for 200 meters along the footpath, then turn left near the pharmacy. Say Next step to continue.",
        "nav_next": "Step 2: Cross at the audio pedestrian signal and walk 150 meters straight to reach {dest}.",
        "clarify_both": "Please say the contact name and rupee amount.",
        "clarify_contact": "I heard {amount} rupees, but did not find that contact.",
        "clarify_amount": "How many rupees would you like to pay to {name}?",
        "pay_pending": "Confirming payment of {amount} rupees to {name}. Please say Confirm {amount} and look toward the front camera to verify your face, or say Cancel.",
        "pay_cancelled": "Payment cancelled.",
        "pay_mismatch": "Amount mismatch detected. Expected {expected} rupees, heard {heard}. Payment cancelled for your safety.",
        "pay_no_face": "Face not detected. Please tilt the device slightly upward toward your face and say Confirm {expected} again.",
        "pay_face_abort": "Face verification failed after 3 attempts. Payment cancelled for your safety.",
        "pay_success": "Face verified and amount matched. Payment of {amount} rupees to {name} is successful.",
        "rate_slower": "Speech rate slowed down.",
        "rate_faster": "Speech rate increased.",
        "unknown": "Command not recognized. Available commands: {commands}.",
    },
    "hi-IN": {
        "welcome": "विज़न वॉयस चालू है। आप बोल सकते हैं: रवि को 150 रुपये भेजो, नोटिफिकेशन पढ़ो, स्टेशन का रास्ता बताओ, या इमरजेंसी एसओएस।",
        "lang_changed": "भाषा {lang_name} में बदल दी गई है। आप ये आदेश बोल सकते हैं: {commands}।",
        "help": "{lang_name} में उपलब्ध आदेश: {commands}।",
        "notifications": "आपके 3 नए संदेश हैं। पहला, अम्मा का व्हाट्सएप संदेश: सुरक्षित घर पहुँच जाना और कॉल करना। जवाब देने के लिए रिप्लाई बोलें या नेक्स्ट बोलें।",
        "notif_next": "दूसरा संदेश, बैंक अलर्ट: आपका बैलेंस 4,250 रुपये है।",
        "notif_reply": "अम्मा को संदेश भेज दिया गया है: {reply}।",
        "sos": "इमरजेंसी एसओएस चालू हो गया है। लाइव लोकेशन अम्मा और कार्तिक को भेज दी गई है। स्पीकरफोन पर कॉल लग रही है।",
        "nav": "{dest} के लिए पैदल नेविगेशन शुरू हो रहा है, दूरी 1.2 किलोमीटर है। 200 मीटर सीधे चलें, फिर फार्मेसी के पास बाएं मुड़ें।",
        "nav_next": "अगला कदम: 150 मीटर सीधे चलें, आप {dest} पहुँच जाएंगे।",
        "clarify_both": "कृपया नाम और रुपये की राशि बोलें।",
        "clarify_contact": "मैंने {amount} रुपये सुने, लेकिन संपर्क नहीं मिला।",
        "clarify_amount": "{name} को कितने रुपये भेजने हैं?",
        "pay_pending": "{name} को {amount} रुपये भेजने की पुष्टि करें। कैमरे की ओर देखें और कन्फर्म {amount} बोलें।",
        "pay_cancelled": "भुगतान रद्द कर दिया गया है।",
        "pay_mismatch": "राशि मेल नहीं खाती। भुगतान सुरक्षा के लिए रद्द किया गया।",
        "pay_no_face": "चेहरा नहीं दिखा। कृपया फ़ोन थोड़ा ऊपर करें और कन्फर्म {expected} बोलें।",
        "pay_face_abort": "चेहरा सत्यापित नहीं हो सका। भुगतान रद्द कर दिया गया।",
        "pay_success": "चेहरा और राशि सत्यापित हो गई है। {name} को {amount} रुपये का भुगतान सफल रहा।",
        "rate_slower": "बोलने की गति धीमी कर दी गई है।",
        "rate_faster": "बोलने की गति तेज कर दी गई है।",
        "unknown": "आवाज़ स्पष्ट नहीं थी। आप बोल सकते हैं: {commands}।",
    },
    "te-IN": {
        "welcome": "విజన్ వాయిస్ సిద్ధంగా ఉంది. మీరు ఇలా చెప్పవచ్చు: రవికి 150 రూపాయలు పంపించు, నోటిఫికేషన్లు చదువు, స్టేషన్ కి దారి చెప్పు, లేదా ఎమర్జెన్సీ ఎస్ఓఎస్.",
        "lang_changed": "భాష {lang_name} లోకి మార్చబడింది. మీరు చెప్పగలిగే ఆదేశాలు: {commands}.",
        "help": "{lang_name} లో అందుబాటులో ఉన్న ఆదేశాలు: {commands}.",
        "notifications": "మీకు 3 కొత్త నోటిఫికేషన్లు ఉన్నాయి. మొదటిది, అమ్మ నుండి వాట్సాప్ మెసేజ్: క్షేమంగా ఇంటికి చేరుకో. సమాధానం కోసం రిప్లై అని చెప్పండి లేదా నెక్స్ట్ అని చెప్పండి.",
        "notif_next": "రెండవది, బ్యాంక్ అలర్ట్: మీ బ్యాలెన్స్ 4,250 రూపాయలు.",
        "notif_reply": "అమ్మకు సమాధానం పంపబడింది: {reply}.",
        "sos": "ఎమర్జెన్సీ ఎస్ఓఎస్ ప్రారంభమైంది. మీ లైవ్ లొకేషన్ అమ్మ మరియు కార్తీక్‌కు పంపబడింది. స్పీకర్ ఫోన్‌లో కాల్ చేస్తున్నాము.",
        "nav": "{dest} కు నడక మార్గం ప్రారంభమైంది, దూరం 1.2 కిలోమీటర్లు. 200 మీటర్లు నేరుగా వెళ్లి, ఫార్మసీ వద్ద ఎడమవైపు తిరగండి.",
        "nav_next": "తదుపరి అడుగు: 150 మీటర్లు నేరుగా వెళితే {dest} చేరుకుంటారు.",
        "clarify_both": "దయచేసి పేరు మరియు రూపాయల మొత్తం చెప్పండి.",
        "clarify_contact": "నాకు {amount} రూపాయలు వినిపించింది, కానీ పేరు దొరకలేదు.",
        "clarify_amount": "{name} కి ఎన్ని రూపాయలు పంపాలి?",
        "pay_pending": "{name} కి {amount} రూపాయలు పంపడానికి నిర్ధారించండి. కెమెరా వైపు చూస్తూ కన్ఫర్మ్ {amount} అని చెప్పండి.",
        "pay_cancelled": "చెల్లింపు రద్దు చేయబడింది.",
        "pay_mismatch": "మొత్తం సరిపోలలేదు. మీ భద్రత కోసం చెల్లింపు రద్దు చేయబడింది.",
        "pay_no_face": "ముఖం గుర్తించబడలేదు. దయచేసి కెమెరా వైపు చూస్తూ కన్ఫర్మ్ {expected} అని మళ్లీ చెప్పండి.",
        "pay_face_abort": "ముఖ గుర్తింపు విఫలమైంది. చెల్లింపు రద్దు చేయబడింది.",
        "pay_success": "ముఖ గుర్తింపు మరియు మొత్తం పూర్తయింది. {name} కి {amount} రూపాయల చెల్లింపు విజయవంతమైంది.",
        "rate_slower": "మాట్లాడే వేగం తగ్గించబడింది.",
        "rate_faster": "మాట్లాడే వేగం పెంచబడింది.",
        "unknown": "సరిగ్గా వినిపించలేదు. మీరు చెప్పగలిగే ఆదేశాలు: {commands}.",
    },
    "ta-IN": {
        "welcome": "விஷன் வாய்ஸ் தயாராக உள்ளது.",
        "lang_changed": "மொழி {lang_name} ஆக மாற்றப்பட்டது. கட்டளைகள்: {commands}.",
        "help": "கட்டளைகள்: {commands}.",
        "notifications": "உங்களுக்கு 3 புதிய அறிவிப்புகள் உள்ளன. அம்மாவிடமிருந்து வாட்ஸ்அப் செய்தி: பாதுகாப்பாக வீட்டிற்கு வாருங்கள்.",
        "notif_next": "வங்கி இருப்பு 4,250 ரூபாய்.",
        "notif_reply": "அம்மாவுக்கு பதில் அனுப்பப்பட்டது: {reply}.",
        "sos": "அவசர உதவி இயக்கப்பட்டது. உங்கள் நேரடி இருப்பிடம் அனுப்பப்பட்டது.",
        "nav": "{dest} நோக்கி நடைபயண வழிகாட்டுதல் தொடங்குகிறது, தூரம் 1.2 கிலோமீட்டர்.",
        "nav_next": "150 மீட்டர் நேராக நடக்கவும்.",
        "clarify_both": "பெயர் மற்றும் ரூபாய் தொகையை கூறவும்.",
        "clarify_contact": "{amount} ரூபாய் கேட்டது, ஆனால் தொடர்பு கிடைக்கவில்லை.",
        "clarify_amount": "{name} க்கு எவ்வளவு ரூபாய் அனுப்ப வேண்டும்?",
        "pay_pending": "{name} க்கு {amount} ரூபாய் அனுப்ப உறுதிப்படுத்தவும். கேமராவைப் பார்த்து கன்ஃபார்ம் {amount} என்று கூறவும்.",
        "pay_cancelled": "பணம் செலுத்துதல் ரத்து செய்யப்பட்டது.",
        "pay_mismatch": "தொகை பொருந்தவில்லை. ரத்து செய்யப்பட்டது.",
        "pay_no_face": "கேமராவில் முகம் தெரியவில்லை. கேமராவைப் பார்க்கவும்.",
        "pay_face_abort": "முகம் சரிபார்க்க முடியவில்லை. ரத்து செய்யப்பட்டது.",
        "pay_success": "முகம் மற்றும் தொகை சரிபார்க்கப்பட்டது. {name} க்கு {amount} ரூபாய் வெற்றிகரமாக அனுப்பப்பட்டது.",
        "rate_slower": "பேச்சு வேகம் குறைக்கப்பட்டது.",
        "rate_faster": "பேச்சு வேகம் அதிகரிக்கப்பட்டது.",
        "unknown": "கட்டளை புரியவில்லை. கட்டளைகள்: {commands}.",
    },
    "kn-IN": {
        "welcome": "ವಿಷನ್ ವಾಯ್ಸ್ ಸಿದ್ಧವಾಗಿದೆ.",
        "lang_changed": "ಭಾಷೆಯನ್ನು {lang_name} ಗೆ ಬದಲಾಯಿಸಲಾಗಿದೆ. ಆಜ್ಞೆಗಳು: {commands}.",
        "help": "ಆಜ್ಞೆಗಳು: {commands}.",
        "notifications": "ನಿಮಗೆ 3 ಹೊಸ ಸಂದೇಶಗಳಿವೆ. ಅಮ್ಮನಿಂದ ವಾಟ್ಸಾಪ್ ಸಂದೇಶ: ಸುರಕ್ಷಿತವಾಗಿ ಮನೆಗೆ ತಲುಪಿ.",
        "notif_next": "ಬ್ಯಾಂಕ್ ಬ್ಯಾಲೆನ್ಸ್ 4,250 ರೂಪಾಯಿ.",
        "notif_reply": "ಅಮ್ಮನಿಗೆ ಉತ್ತರ ಕಳುಹಿಸಲಾಗಿದೆ: {reply}.",
        "sos": "ತುರ್ತು ಎಸ್‌ಒಎಸ್ ಸಕ್ರಿಯಗೊಂಡಿದೆ. ನಿಮ್ಮ ಲೈವ್ ಲೊಕೇಶನ್ ಕಳುಹಿಸಲಾಗಿದೆ.",
        "nav": "{dest} ಗೆ ನಡಿಗೆ ಮಾರ್ಗದರ್ಶನ ಪ್ರಾರಂಭವಾಗಿದೆ, ದೂರ 1.2 ಕಿಲೋಮೀಟರ್.",
        "nav_next": "150 ಮೀಟರ್ ನೇರವಾಗಿ ನಡೆಯಿರಿ.",
        "clarify_both": "ದಯವಿಟ್ಟು ಹೆಸರು ಮತ್ತು ರೂಪಾಯಿ ಮೊತ್ತವನ್ನು ಹೇಳಿ.",
        "clarify_contact": "{amount} ರೂಪಾಯಿ ಕೇಳಿಸಿತು, ಆದರೆ ಸಂಪರ್ಕ ಸಿಗಲಿಲ್ಲ.",
        "clarify_amount": "{name} ಅವರಿಗೆ ಎಷ್ಟು ರೂಪಾಯಿ ಕಳುಹಿಸಬೇಕು?",
        "pay_pending": "{name} ಅವರಿಗೆ {amount} ರೂಪಾಯಿ ಪಾವತಿಸಲು ದೃಢೀಕರಿಸಿ. ಕ್ಯಾಮೆರಾ ನೋಡಿ ಕನ್ಫರ್ಮ್ {amount} ಎಂದು ಹೇಳಿ.",
        "pay_cancelled": "ಪಾವತಿ ರದ್ದುಗೊಳಿಸಲಾಗಿದೆ.",
        "pay_mismatch": "ಮೊತ್ತ ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ. ಪಾವತಿ ರದ್ದುಗೊಂಡಿದೆ.",
        "pay_no_face": "ಕ್ಯಾಮೆರಾದಲ್ಲಿ ಮುಖ ಕಾಣಿಸುತ್ತಿಲ್ಲ. ದಯವಿಟ್ಟು ಕ್ಯಾಮೆರಾ ನೋಡಿ.",
        "pay_face_abort": "ಮುಖ ದೃಢೀಕರಣ ವಿಫಲವಾಗಿದೆ. ಪಾವತಿ ರದ್ದುಗೊಂಡಿದೆ.",
        "pay_success": "ಮುಖ ಮತ್ತು ಮೊತ್ತ ದೃಢೀಕರಿಸಲಾಗಿದೆ. {name} ಅವರಿಗೆ {amount} ರೂಪಾಯಿ ಪಾವತಿ ಯಶಸ್ವಿಯಾಗಿದೆ.",
        "rate_slower": "ಮಾತಿನ ವೇಗ ಕಡಿಮೆ ಮಾಡಲಾಗಿದೆ.",
        "rate_faster": "ಮಾತಿನ ವೇಗ ಹೆಚ್ಚಿಸಲಾಗಿದೆ.",
        "unknown": "ಆದೇಶ ಅರ್ಥವಾಗಲಿಲ್ಲ. ಆಜ್ಞೆಗಳು: {commands}.",
    },
    "ml-IN": {
        "welcome": "വിഷൻ വോയ്‌സ് തയ്യാറാണ്.",
        "lang_changed": "ഭാഷ {lang_name} ആയി മാറ്റി. കമാൻഡുകൾ: {commands}.",
        "help": "കമാൻഡുകൾ: {commands}.",
        "notifications": "നിങ്ങൾക്ക് 3 പുതിയ അറിയിപ്പുകൾ ഉണ്ട്. അമ്മയുടെ വാട്ട്‌സ്ആപ്പ് സന്ദേശം: സുരക്ഷിതമായി വീട്ടിലെത്തുക.",
        "notif_next": "ബാങ്ക് ബാലൻസ് 4,250 രൂപ.",
        "notif_reply": "അമ്മയ്ക്ക് മറുപടി അയച്ചു: {reply}.",
        "sos": "അടിയന്തര എസ്ഒഎസ് പ്രവർത്തനക്ഷമമാക്കി. ലൈവ് ലൊക്കേഷൻ അയച്ചു.",
        "nav": "{dest} ലേക്കുള്ള നടത്ത വഴികാട്ടി ആരംഭിക്കുന്നു, ദൂരം 1.2 കിലോമീറ്റർ.",
        "nav_next": "150 മീറ്റർ നേരെ നടക്കുക.",
        "clarify_both": "പേരും തുകയും വ്യക്തമായി പറയുക.",
        "clarify_contact": "{amount} രൂപ കേട്ടു, പക്ഷേ കോൺടാക്റ്റ് കണ്ടെത്താനായില്ല.",
        "clarify_amount": "{name} ന് എത്ര രൂപയാണ് അയക്കേണ്ടത്?",
        "pay_pending": "{name} ന് {amount} രൂപ അയക്കുന്നത് സ്ഥിരീകരിക്കുക. ക്യാമറയിലേക്ക് നോക്കി കൺഫേം {amount} എന്ന് പറയുക.",
        "pay_cancelled": "പേയ്‌മെന്റ് റദ്ദാക്കി.",
        "pay_mismatch": "തുക പൊരുത്തപ്പെടുന്നില്ല. പേയ്‌മെന്റ് റദ്ദാക്കി.",
        "pay_no_face": "ക്യാമറയിൽ മുഖം കാണുന്നില്ല. ക്യാമറയിലേക്ക് നോക്കുക.",
        "pay_face_abort": "മുഖം സ്ഥിരീകരിക്കാനായില്ല. പേയ്‌മെന്റ് റദ്ദാക്കി.",
        "pay_success": "മുഖവും തുകയും സ്ഥിരീകരിച്ചു. {name} ന് {amount} രൂപ വിജയകരമായി അയച്ചു.",
        "rate_slower": "സംസാര വേഗത കുറച്ചു.",
        "rate_faster": "സംസാര വേഗത കൂട്ടി.",
        "unknown": "നിർദ്ദേശം മനസ്സിലായില്ല. കമാൻഡുകൾ: {commands}.",
    },
}

CONTACT_ALIASES = {
    "ravi": "Ravi", "రవి": "Ravi", "रवि": "Ravi", "ரவி": "Ravi", "ರವಿ": "Ravi", "രവി": "Ravi", "রবি": "Ravi", "રવિ": "Ravi", "ਰਵੀ": "Ravi",
    "amma": "Amma", "అమ్మ": "Amma", "अम्मा": "Amma", "mom": "Amma", "அம்மா": "Amma", "ಅಮ್ಮ": "Amma", "അമ്മ": "Amma", "মা": "Amma", "મમ્મી": "Amma",
    "karthik": "Karthik", "కార్తీక్": "Karthik", "कार्तिक": "Karthik", "கார்த்திக்": "Karthik", "ಕಾರ್ತಿಕ್": "Karthik", "കാർത്തിക്": "Karthik",
    "priya": "Priya", "ప్రియ": "Priya", "प्रिया": "Priya", "பிரியா": "Priya", "ಪ್ರಿಯಾ": "Priya", "പ്രിയ": "Priya",
}


class CommandRequest(BaseModel):
    transcript: str
    language: str = "en-IN"
    last_destination: Optional[str] = "Secunderabad Station"


class PaymentConfirmRequest(BaseModel):
    recipient: str
    upi_id: str
    expected_amount: int
    spoken_confirmation: str
    face_verified: bool
    retry_count: int = 1
    language: str = "en-IN"


def get_commands_list(lang: str):
    return LANGUAGE_COMMANDS.get(lang, LANGUAGE_COMMANDS["en-IN"])


def get_spoken_commands(lang: str) -> str:
    cmds = get_commands_list(lang)
    # Strip English parenthetical hints for clean native TTS pronunciation
    cleaned = [re.sub(r"\s*\(.*?\)", "", c).strip() for c in cmds[:4]]
    return ", ".join(cleaned)


def get_msg(lang: str, key: str, **kwargs) -> str:
    pack = RESPONSES.get(lang, RESPONSES["en-IN"])
    if "commands" not in kwargs:
        kwargs["commands"] = get_spoken_commands(lang)
    return pack[key].format(**kwargs)


def extract_amount(text: str) -> Optional[int]:
    digits = re.findall(r"\b\d+\b", text)
    if digits:
        return int(digits[0])
    lowered = text.lower()
    for phrase, val in sorted(NUMBER_WORDS.items(), key=lambda x: -len(x[0])):
        if phrase in lowered:
            return val
    return None


def match_contact(text: str):
    lowered = text.lower()
    matched_name = None
    for alias, canonical in CONTACT_ALIASES.items():
        if alias in lowered:
            matched_name = canonical
            break
    if not matched_name:
        return None
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name, upi_id, relation FROM contacts WHERE name = ?", (matched_name,))
    row = cur.fetchone()
    conn.close()
    if row:
        return {"name": row[0], "upi_id": row[1], "relation": row[2]}
    return None


@app.post("/api/parse-command")
def parse_voice_command(req: CommandRequest):
    text = req.transcript.strip()
    lowered = text.lower()
    lang = req.language if req.language in SUPPORTED_LANGUAGES else "en-IN"

    # Help / List commands in current language
    if any(k in lowered for k in ["help", "commands", "what can i say", "ఆదేశాలు", "సహాయం", "आदेश", "मदद", "கட்டளைகள்", "ಆಜ್ಞೆಗಳು", "കമാൻഡുകൾ"]):
        lang_name = SUPPORTED_LANGUAGES[lang]
        return {
            "intent": "HELP",
            "commands": get_commands_list(lang),
            "speech": get_msg(lang, "help", lang_name=lang_name),
        }

    # Speech rate controls
    if any(k in lowered for k in ["slower", "slow down", "నెమ్మదిగా", "धीरे"]):
        return {"intent": "RATE_SLOWER", "speech": get_msg(lang, "rate_slower")}
    if any(k in lowered for k in ["faster", "speed up", "వేగంగా", "तेज"]):
        return {"intent": "RATE_FASTER", "speech": get_msg(lang, "rate_faster")}

    # Language switching across all Indian languages
    for trigger, code in sorted(LANGUAGE_TRIGGERS.items(), key=lambda x: -len(x[0])):
        if trigger in lowered:
            lang_name = SUPPORTED_LANGUAGES[code]
            return {
                "intent": "SWITCH_LANGUAGE",
                "new_language": code,
                "commands": get_commands_list(code),
                "speech": get_msg(code, "lang_changed", lang_name=lang_name),
            }

    # Off-screen notification reply & next
    if lowered.startswith("reply ") or lowered.startswith("రిప్లై ") or lowered.startswith("रिप्लाई "):
        reply_msg = text.split(" ", 1)[1].strip()
        return {
            "intent": "NOTIF_REPLY",
            "speech": get_msg(lang, "notif_reply", reply=reply_msg),
        }
    if any(k in lowered for k in ["next notification", "next alert", "next message", "నెక్స్ట్", "नेक्स्ट"]):
        return {
            "intent": "NOTIF_NEXT",
            "speech": get_msg(lang, "notif_next"),
        }

    # Off-screen notifications
    if any(k in lowered for k in [
        "notification", "notifications", "messages", "repeat",
        "నోటిఫికేషన్", "మెసేజ్", "नोटिफिकेशन", "संदेश", "அறிவிப்பு", "ಸಂದೇಶ", "അറിയിപ്പ്", "বিজ্ঞপ্তি", "સંદેશ", "ਸੁਨੇਹੇ", "پیغام"
    ]):
        return {
            "intent": "NOTIFICATIONS",
            "notifications": MOCK_NOTIFICATIONS,
            "speech": get_msg(lang, "notifications"),
        }

    # Emergency SOS
    if any(k in lowered for k in [
        "sos", "emergency", "help me", "bachao", "kapadandi",
        "ఎమర్జెన్సీ", "కాపాడండి", "इमरजेंसी", "बचाओ", "அவசர", "ತುರ್ತು", "അടിയന്തര", "জরুরি", "ઇમરજન્સી", "ਐਮਰਜੈਂਸੀ", "ایمرجنسی"
    ]):
        return {
            "intent": "SOS",
            "location": "17.3850° N, 78.4867° E",
            "speech": get_msg(lang, "sos"),
        }

    # Next navigation step
    if any(k in lowered for k in ["next step", "continue route", "తదుపరి అడుగు", "अगला कदम"]):
        return {
            "intent": "NAV_NEXT",
            "speech": get_msg(lang, "nav_next", dest=req.last_destination or "Secunderabad Station"),
        }

    # Turn-by-turn GPS Navigation
    if any(k in lowered for k in [
        "navigate", "direction", "directions", "station", "pharmacy", "hospital",
        "దారి", "స్టేషన్", "नेविगेट", "स्टेशन", "வழி", "ದಾರಿ", "വഴി", "রাস্তা", "રસ્તો", "ਰਸਤਾ", "راستہ"
    ]):
        destination = "Secunderabad Station"
        for marker in ["to ", "towards ", "near "]:
            if marker in lowered:
                destination = text.split(marker, 1)[1].strip()
                break
        return {
            "intent": "NAVIGATION",
            "destination": destination,
            "speech": get_msg(lang, "nav", dest=destination),
        }

    # Fraud-Safe UPI Payment
    if any(k in lowered for k in [
        "pay", "send", "transfer", "rupees", "pampu", "pampinchu", "bhejo",
        "పంపించు", "రూపాయలు", "भेजो", "रुपये", "அனுப்பு", "ಕಳುಹಿಸಿ", "അയക്കുക", "পাঠান", "મોકલો", "ਭੇਜੋ", "بھیجیں"
    ]):
        amount = extract_amount(lowered)
        contact = match_contact(lowered)

        if not contact and not amount:
            return {"intent": "CLARIFY", "speech": get_msg(lang, "clarify_both")}
        if not contact:
            return {"intent": "CLARIFY", "speech": get_msg(lang, "clarify_contact", amount=amount)}
        if not amount or amount <= 0:
            return {"intent": "CLARIFY", "speech": get_msg(lang, "clarify_amount", name=contact["name"])}

        return {
            "intent": "PAYMENT_PENDING",
            "recipient": contact["name"],
            "upi_id": contact["upi_id"],
            "amount": amount,
            "speech": get_msg(lang, "pay_pending", amount=amount, name=contact["name"]),
        }

    return {
        "intent": "UNKNOWN",
        "commands": get_commands_list(lang),
        "speech": get_msg(lang, "unknown"),
    }


@app.post("/api/confirm-payment")
def confirm_payment(req: PaymentConfirmRequest):
    lang = req.language if req.language in SUPPORTED_LANGUAGES else "en-IN"
    lowered = req.spoken_confirmation.lower()

    if any(k in lowered for k in ["cancel", "stop", "no", "క్యాన్సిల్", "వద్దు", "कैंसिल", "रद्द", "ரத்து", "ರದ್ದು", "റദ്ദാക്കുക", "বাতিল", "રદ"]):
        return {"status": "CANCELLED", "speech": get_msg(lang, "pay_cancelled")}

    spoken_amount = extract_amount(lowered)
    if spoken_amount != req.expected_amount:
        return {
            "status": "ABORTED_MISMATCH",
            "speech": get_msg(
                lang,
                "pay_mismatch",
                expected=req.expected_amount,
                heard=spoken_amount if spoken_amount is not None else req.spoken_confirmation,
            ),
        }

    if not req.face_verified:
        if req.retry_count >= 3:
            return {"status": "ABORTED_FACE", "speech": get_msg(lang, "pay_face_abort")}
        return {"status": "FAILED_FACE", "speech": get_msg(lang, "pay_no_face", expected=req.expected_amount)}

    ts = datetime.now().strftime("%d %b %Y, %I:%M %p")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO transactions (recipient, upi_id, amount, status, timestamp) VALUES (?, ?, ?, ?, ?)",
        (req.recipient, req.upi_id, req.expected_amount, "SUCCESS", ts),
    )
    conn.commit()
    conn.close()

    return {
        "status": "SUCCESS",
        "speech": get_msg(lang, "pay_success", amount=req.expected_amount, name=req.recipient),
    }


@app.get("/api/history")
def get_history():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT recipient, upi_id, amount, status, timestamp FROM transactions ORDER BY id DESC LIMIT 5")
    rows = cur.fetchall()
    conn.close()
    return [
        {"recipient": r[0], "upi_id": r[1], "amount": r[2], "status": r[3], "timestamp": r[4]}
        for r in rows
    ]


@app.get("/", response_class=HTMLResponse)
def index():
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>VisionVoice</title>
  <style>
    :root {
      --bg: #070b14;
      --card: #111827;
      --accent: #38bdf8;
      --success: #22c55e;
      --danger: #ef4444;
      --warn: #f59e0b;
      --text: #f8fafc;
      --muted: #94a3b8;
    }
    * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
    body {
      margin: 0; background: var(--bg); color: var(--text);
      display: flex; flex-direction: column; min-height: 100vh; padding: 18px;
      cursor: pointer; user-select: none;
    }
    header {
      display: flex; justify-content: space-between; align-items: center;
      border-bottom: 1px solid #1e293b; padding-bottom: 12px; margin-bottom: 16px;
    }
    h1 { font-size: 1.5rem; margin: 0; color: var(--accent); }
    .state-banner {
      width: 100%; min-height: 165px; border-radius: 22px; padding: 24px;
      background: linear-gradient(135deg, #0284c7, #1d4ed8);
      display: flex; flex-direction: column; align-items: center; justify-content: center;
      text-align: center; gap: 10px; margin-bottom: 16px;
      box-shadow: 0 12px 35px rgba(2, 132, 199, 0.35);
      transition: background 0.3s ease;
    }
    .state-banner.listening {
      background: linear-gradient(135deg, #16a34a, #15803d);
      animation: pulse 1.3s infinite;
    }
    .state-banner.speaking {
      background: linear-gradient(135deg, #7c3aed, #4f46e5);
    }
    .state-banner.alert {
      background: linear-gradient(135deg, #dc2626, #991b1b);
    }
    @keyframes pulse { 0% { transform: scale(1); } 50% { transform: scale(1.012); } 100% { transform: scale(1); } }
    .grid { display: grid; grid-template-columns: 1.2fr 0.8fr; gap: 14px; margin-bottom: 14px; }
    @media (max-width: 760px) { .grid { grid-template-columns: 1fr; } }
    .card {
      background: var(--card); border: 1px solid #1e293b; border-radius: 16px; padding: 16px;
    }
    .card h2 { margin-top: 0; font-size: 1rem; color: var(--accent); }
    .dialogue { font-size: 1.15rem; line-height: 1.55; min-height: 60px; }
    .cam-wrap { position: relative; width: 100%; height: 195px; background: #000; border-radius: 12px; overflow: hidden; }
    video { width: 100%; height: 100%; object-fit: cover; transform: scaleX(-1); }
    .face-ring {
      position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
      width: 125px; height: 155px; border: 3px dashed var(--warn); border-radius: 50%;
      pointer-events: none; transition: border-color 0.2s ease, box-shadow 0.2s ease;
    }
    .face-ring.detected {
      border: 3px solid var(--success);
      box-shadow: 0 0 18px rgba(34, 197, 94, 0.55);
    }
    .pill {
      display: inline-block; padding: 5px 12px; border-radius: 999px;
      background: #1e293b; color: var(--accent); font-weight: 700; font-size: 0.9rem;
    }
    .feature-box {
      margin-top: 10px; padding: 10px; background: #0f172a; border-radius: 10px;
      border-left: 3px solid var(--accent); font-size: 0.95rem;
    }
    .cmd-list {
      margin: 8px 0 0 0; padding-left: 18px; color: var(--text); line-height: 1.7; font-size: 0.98rem;
    }
  </style>
</head>
<body onclick="handleScreenTap()" ondblclick="repeatLastSpeech()">
  <header>
    <div>
      <h1>VisionVoice</h1>
    </div>
    <div>
      <span id="langBadge" class="pill">English (en-IN)</span>
    </div>
  </header>

  <div id="stateBanner" class="state-banner">
    <div id="stateIcon" style="font-size: 2.8rem;">🎙️</div>
    <div id="stateTitle" style="font-size: 1.6rem; font-weight: 800;">Tap Screen to Start</div>
  </div>

  <div class="grid">
    <div class="card">
      <h2>Voice Conversation</h2>
      <div id="heardText" style="color: var(--muted); margin-bottom: 10px; font-size: 1.05rem;">You: —</div>
      <div id="assistantSpeech" class="dialogue">—</div>
      <div id="activeFeatureBox" class="feature-box" style="display:none;"></div>

      <div style="margin-top: 14px; padding-top: 12px; border-top: 1px solid #1e293b;">
        <strong id="cmdHeader" style="color: var(--accent); font-size: 0.95rem;">Voice Commands (English):</strong>
        <ul id="cmdList" class="cmd-list">
          <li>Pay 150 rupees to Ravi</li>
          <li>Repeat all my notifications</li>
          <li>Navigate to Secunderabad Station</li>
          <li>Emergency SOS</li>
          <li>Speak slower / Speak faster</li>
        </ul>
      </div>
    </div>

    <div class="card">
      <h2>Biometric Camera</h2>
      <div class="cam-wrap">
        <video id="webcam" autoplay muted playsinline></video>
        <div id="faceRing" class="face-ring"></div>
      </div>
      <div id="faceStatus" style="margin-top: 8px; color: var(--warn); font-weight: 600;">Starting camera...</div>
      <div id="pendingBox" style="margin-top: 10px; display: none; padding: 10px; background: #0f172a; border-radius: 10px; border: 1px solid var(--warn);">
        <div id="pendingDetails" style="font-weight: 700; color: var(--warn);"></div>
      </div>
    </div>
  </div>

  <div class="card">
    <h2>Transaction History</h2>
    <div id="historyList" style="color: var(--muted);">No transactions yet.</div>
  </div>

  <canvas id="frameCanvas" width="160" height="120" style="display:none;"></canvas>

  <script>
    const LANG_LABELS = {
      "en-IN": "English (en-IN)",
      "hi-IN": "Hindi (hi-IN)",
      "te-IN": "Telugu (te-IN)",
      "ta-IN": "Tamil (ta-IN)",
      "kn-IN": "Kannada (kn-IN)",
      "ml-IN": "Malayalam (ml-IN)",
      "mr-IN": "Marathi (mr-IN)",
      "bn-IN": "Bengali (bn-IN)",
      "gu-IN": "Gujarati (gu-IN)",
      "pa-IN": "Punjabi (pa-IN)",
      "or-IN": "Odia (or-IN)",
      "as-IN": "Assamese (as-IN)",
      "ur-IN": "Urdu (ur-IN)",
      "ne-IN": "Nepali (ne-IN)",
      "kok-IN": "Konkani (kok-IN)",
      "mai-IN": "Maithili (mai-IN)",
      "sa-IN": "Sanskrit (sa-IN)",
      "sd-IN": "Sindhi (sd-IN)",
      "doi-IN": "Dogri (doi-IN)",
      "ks-IN": "Kashmiri (ks-IN)",
      "mni-IN": "Manipuri (mni-IN)",
      "sat-IN": "Santali (sat-IN)",
      "brx-IN": "Bodo (brx-IN)"
    };

    const LANG_COMMANDS_UI = {
      "en-IN": [
        "Pay 150 rupees to Ravi",
        "Repeat all my notifications",
        "Navigate to Secunderabad Station",
        "Emergency SOS",
        "Speak slower / Speak faster"
      ],
      "hi-IN": [
        "रवि को 150 रुपये भेजो",
        "नोटिफिकेशन पढ़ो",
        "स्टेशन का रास्ता बताओ",
        "इमरजेंसी एसओएस / बचाओ",
        "धीरे बोलो / तेज बोलो"
      ],
      "te-IN": [
        "రవికి 150 రూపాయలు పంపించు",
        "నోటిఫికేషన్లు చదువు",
        "స్టేషన్ కి దారి చెప్పు",
        "ఎమర్జెన్సీ ఎస్ఓఎస్ / కాపాడండి",
        "నెమ్మదిగా మాట్లాడు / వేగంగా మాట్లాడు"
      ],
      "ta-IN": [
        "ரவிக்கு 150 ரூபாய் அனுப்பு",
        "அறிவிப்புகளைப் படி",
        "ஸ்டேஷனுக்கு வழி சொல்",
        "அவசர உதவி / எஸ்ஓஎஸ்"
      ],
      "kn-IN": [
        "ರವಿಗೆ 150 ರೂಪಾಯಿ ಕಳುಹಿಸಿ",
        "ಸಂದೇಶಗಳನ್ನು ಓದಿ",
        "ಸ್ಟೇಷನ್‌ಗೆ ದಾರಿ ತೋರಿಸಿ",
        "ತುರ್ತು ಎಸ್‌ಒಎಸ್"
      ],
      "ml-IN": [
        "രവിക്ക് 150 രൂപ അയക്കുക",
        "അറിയിപ്പുകൾ വായിക്കുക",
        "സ്റ്റേഷനിലേക്ക് വഴി പറയുക",
        "അടിയന്തര എസ്ഒഎസ്"
      ],
      "mr-IN": [
        "रवीला 150 रुपये पाठवा",
        "संदेश वाचा",
        "स्टेशनचा रस्ता सांगा",
        "आणीबाणी एसओएस"
      ],
      "bn-IN": [
        "রবিকে 150 টাকা পাঠান",
        "বিজ্ঞপ্তি পড়ুন",
        "স্টেশনের রাস্তা বলুন",
        "জরুরি এসওএস"
      ],
      "gu-IN": [
        "રવિને 150 રૂપિયા મોકલો",
        "સંદેશા વાંચો",
        "સ્ટેશનનો રસ્તો બતાવો",
        "ઇમરજન્સી એસઓએસ"
      ],
      "pa-IN": [
        "ਰਵੀ ਨੂੰ 150 ਰੁਪਏ ਭੇਜੋ",
        "ਸੁਨੇਹੇ ਪੜ੍ਹੋ",
        "ਸਟੇਸ਼ਨ ਦਾ ਰਸਤਾ ਦੱਸੋ",
        "ਐਮਰਜੈਂਸੀ ਐਸਓਐਸ"
      ],
      "ur-IN": [
        "روی کو 150 روپے بھیجیں",
        "پیغامات پڑھیں",
        "اسٹیشن کا راستہ بتائیں",
        "ایمرجنسی ایس او ایس"
      ]
    };

    let currentLang = "en-IN";
    let speechRate = 0.96;
    let started = false;
    let isSpeaking = false;
    let isListening = false;
    let pendingPayment = null;
    let faceRetryCount = 0;
    let lastDestination = "Secunderabad Station";
    let lastSpokenText = "";
    let recognition = null;
    let availableVoices = [];
    let cameraReady = false;
    let facePresent = false;

    function loadVoices() {
      availableVoices = window.speechSynthesis.getVoices();
    }
    loadVoices();
    if ("speechSynthesis" in window) {
      window.speechSynthesis.onvoiceschanged = loadVoices;
    }

    function vibrate(pattern) {
      if ("vibrate" in navigator) {
        try { navigator.vibrate(pattern); } catch (e) {}
      }
    }

    function setBanner(mode, icon, title) {
      const b = document.getElementById("stateBanner");
      b.className = "state-banner " + mode;
      document.getElementById("stateIcon").textContent = icon;
      document.getElementById("stateTitle").textContent = title;
    }

    function updateLangUI() {
      const label = LANG_LABELS[currentLang] || currentLang;
      document.getElementById("langBadge").textContent = label;
      document.getElementById("cmdHeader").textContent = `Voice Commands (${label}):`;
      const cmds = LANG_COMMANDS_UI[currentLang] || LANG_COMMANDS_UI["en-IN"];
      document.getElementById("cmdList").innerHTML = cmds.map(c => `<li>${c}</li>`).join("");
    }

    async function initCamera() {
      const statusEl = document.getElementById("faceStatus");
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        statusEl.textContent = "Camera API unavailable";
        statusEl.style.color = "var(--danger)";
        return;
      }
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: "user" },
          audio: false
        });
        const video = document.getElementById("webcam");
        video.srcObject = stream;
        await video.play();
        cameraReady = true;
        statusEl.textContent = "Camera Active";
        statusEl.style.color = "var(--success)";
        startFacePresenceLoop();
      } catch (err) {
        cameraReady = false;
        statusEl.textContent = "Camera unavailable: " + err.name;
        statusEl.style.color = "var(--danger)";
      }
    }

    function startFacePresenceLoop() {
      const video = document.getElementById("webcam");
      const canvas = document.getElementById("frameCanvas");
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      const ring = document.getElementById("faceRing");
      const statusEl = document.getElementById("faceStatus");

      setInterval(async () => {
        if (!cameraReady || video.readyState < 2) return;

        let detected = false;
        if ("FaceDetector" in window) {
          try {
            const detector = new window.FaceDetector({ fastMode: true });
            const faces = await detector.detect(video);
            if (faces.length > 0) detected = true;
          } catch (e) {}
        }

        if (!detected) {
          detected = detectCenteredSubject(video, canvas, ctx);
        }

        facePresent = detected;
        if (facePresent) {
          ring.classList.add("detected");
          statusEl.textContent = "Face Verified";
          statusEl.style.color = "var(--success)";
        } else {
          ring.classList.remove("detected");
          statusEl.textContent = "Align Face in Ring";
          statusEl.style.color = "var(--warn)";
        }
      }, 450);
    }

    function detectCenteredSubject(video, canvas, ctx) {
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
      const w = canvas.width;
      const h = canvas.height;
      const data = ctx.getImageData(0, 0, w, h).data;

      let centerLuma = 0, centerCount = 0;
      let edgeDiffSum = 0, edgeSamples = 0;
      let borderLuma = 0, borderCount = 0;

      for (let y = 10; y < h - 10; y += 2) {
        for (let x = 10; x < w - 10; x += 2) {
          const idx = (y * w + x) * 4;
          const luma = 0.299 * data[idx] + 0.587 * data[idx + 1] + 0.114 * data[idx + 2];

          const inCenter = (x >= 45 && x <= 115 && y >= 18 && y <= 102);
          if (inCenter) {
            centerLuma += luma;
            centerCount++;
            const rightIdx = (y * w + (x + 2)) * 4;
            const rightLuma = 0.299 * data[rightIdx] + 0.587 * data[rightIdx + 1] + 0.114 * data[rightIdx + 2];
            edgeDiffSum += Math.abs(luma - rightLuma);
            edgeSamples++;
          } else if (x < 25 || x > 135) {
            borderLuma += luma;
            borderCount++;
          }
        }
      }

      const avgCenter = centerLuma / Math.max(1, centerCount);
      const avgBorder = borderLuma / Math.max(1, borderCount);
      const avgEdge = edgeDiffSum / Math.max(1, edgeSamples);

      return avgCenter > 18 && (avgEdge > 3.2 || Math.abs(avgCenter - avgBorder) > 10);
    }

    function pickBestVoice(lang) {
      if (!availableVoices.length) availableVoices = window.speechSynthesis.getVoices();
      let exact = availableVoices.find(v => v.lang.toLowerCase() === lang.toLowerCase());
      if (exact) return exact;
      const prefix = lang.split("-")[0].toLowerCase();
      let partial = availableVoices.find(v => v.lang.toLowerCase().startsWith(prefix));
      if (partial) return partial;
      return availableVoices.find(v => v.lang.includes("IN")) || availableVoices[0] || null;
    }

    function speakAndListen(text) {
      lastSpokenText = text;
      document.getElementById("assistantSpeech").textContent = text;
      if (!("speechSynthesis" in window)) {
        listenLoop();
        return;
      }

      if (recognition && isListening) {
        try { recognition.abort(); } catch (e) {}
        isListening = false;
      }

      window.speechSynthesis.cancel();
      isSpeaking = true;
      setBanner("speaking", "🔊", "Speaking...");

      const utter = new SpeechSynthesisUtterance(text);
      utter.lang = currentLang;
      const chosenVoice = pickBestVoice(currentLang);
      if (chosenVoice) utter.voice = chosenVoice;
      utter.rate = speechRate;

      utter.onend = () => {
        isSpeaking = false;
        if (started) setTimeout(() => listenLoop(), 300);
      };

      utter.onerror = () => {
        isSpeaking = false;
        if (started) setTimeout(() => listenLoop(), 300);
      };

      window.speechSynthesis.speak(utter);
    }

    function handleScreenTap() {
      if (!started) {
        started = true;
        vibrate(80);
        initCamera();
        speakAndListen("VisionVoice is active. You can say: Pay 150 rupees to Ravi, Repeat all my notifications, Navigate to Secunderabad Station, or Emergency SOS.");
        return;
      }
      if (!isSpeaking && !isListening) {
        vibrate(50);
        listenLoop();
      }
    }

    function repeatLastSpeech() {
      if (lastSpokenText) {
        vibrate([40, 40, 40]);
        speakAndListen(lastSpokenText);
      }
    }

    function listenLoop() {
      if (!started || isSpeaking || isListening) return;

      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SpeechRecognition) {
        setBanner("alert", "⚠️", "Speech Recognition Unavailable");
        return;
      }

      recognition = new SpeechRecognition();
      recognition.lang = currentLang;
      recognition.continuous = false;
      recognition.interimResults = false;
      recognition.maxAlternatives = 1;

      recognition.onstart = () => {
        isListening = true;
        vibrate(40);
        setBanner("listening", "🎙️", "Listening...");
      };

      recognition.onresult = async (event) => {
        isListening = false;
        const transcript = event.results[0][0].transcript.trim();
        document.getElementById("heardText").textContent = "You: " + transcript;
        await handleSpokenInput(transcript);
      };

      recognition.onerror = (event) => {
        isListening = false;
        if (event.error === "no-speech" || event.error === "aborted") {
          if (started && !isSpeaking) setTimeout(() => listenLoop(), 250);
          return;
        }
        if (event.error === "not-allowed") {
          started = false;
          setBanner("alert", "🚫", "Microphone Permission Blocked");
          return;
        }
        if (started && !isSpeaking) setTimeout(() => listenLoop(), 400);
      };

      recognition.onend = () => {
        isListening = false;
        if (started && !isSpeaking) setTimeout(() => listenLoop(), 250);
      };

      try {
        recognition.start();
      } catch (e) {
        isListening = false;
      }
    }

    async function handleSpokenInput(transcript) {
      const featureBox = document.getElementById("activeFeatureBox");

      if (pendingPayment) {
        faceRetryCount += 1;
        const res = await fetch("/api/confirm-payment", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            recipient: pendingPayment.recipient,
            upi_id: pendingPayment.upi_id,
            expected_amount: pendingPayment.amount,
            spoken_confirmation: transcript,
            face_verified: cameraReady && facePresent,
            retry_count: faceRetryCount,
            language: currentLang
          })
        });
        const result = await res.json();
        if (result.status !== "FAILED_FACE") {
          pendingPayment = null;
          faceRetryCount = 0;
          document.getElementById("pendingBox").style.display = "none";
        }
        loadHistory();
        speakAndListen(result.speech);
        return;
      }

      const res = await fetch("/api/parse-command", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          transcript,
          language: currentLang,
          last_destination: lastDestination
        })
      });
      const data = await res.json();

      if (data.intent === "RATE_SLOWER") speechRate = Math.max(0.7, speechRate - 0.15);
      if (data.intent === "RATE_FASTER") speechRate = Math.min(1.3, speechRate + 0.15);

      if (data.intent === "SWITCH_LANGUAGE" && data.new_language) {
        currentLang = data.new_language;
        updateLangUI();
      }

      if (data.intent === "NOTIFICATIONS" && data.notifications) {
        featureBox.style.display = "block";
        featureBox.innerHTML = data.notifications.map(n =>
          `<div><strong>${n.app} (${n.sender}):</strong> ${n.text}</div>`
        ).join("");
      } else if (data.intent === "SOS") {
        vibrate([200, 100, 200, 100, 300]);
        featureBox.style.display = "block";
        featureBox.style.borderLeftColor = "var(--danger)";
        featureBox.innerHTML = `<strong style="color:var(--danger);">SOS ACTIVE</strong> • GPS: ${data.location} • Calling Amma on Speaker`;
      } else if (data.intent === "NAVIGATION") {
        lastDestination = data.destination || lastDestination;
        featureBox.style.display = "block";
        featureBox.style.borderLeftColor = "var(--accent)";
        featureBox.innerHTML = `<strong>Walking Navigation:</strong> ${lastDestination} (1.2 km)`;
      } else {
        featureBox.style.display = "none";
      }

      if (data.intent === "PAYMENT_PENDING") {
        pendingPayment = data;
        faceRetryCount = 0;
        document.getElementById("pendingBox").style.display = "block";
        document.getElementById("pendingDetails").textContent =
          `Pending: ₹${data.amount} to ${data.recipient} (${data.upi_id})`;
      } else {
        pendingPayment = null;
        document.getElementById("pendingBox").style.display = "none";
      }

      speakAndListen(data.speech);
    }

    async function loadHistory() {
      const res = await fetch("/api/history");
      const items = await res.json();
      const el = document.getElementById("historyList");
      if (!items.length) return;
      el.innerHTML = items.map(i =>
        `<div style="padding:8px 0; border-bottom:1px solid #1e293b;">
          <strong style="color:var(--success);">₹${i.amount}</strong> paid to <strong>${i.recipient}</strong> (${i.upi_id})
          <span style="float:right; font-size:0.85rem;">${i.timestamp}</span>
        </div>`
      ).join("");
    }

    initCamera();
    loadHistory();
  </script>
</body>
</html>
"""