hindi_words = {
    "aa", "aadhaar", "aapke", "aaya", "aayega", "ab", "abhi", "achanak", "apna", "apne", "aur", "baad", "baar", "baare", "baat", "badha", "badhani", "bahut", "band", "bar",
    "bata", "batao", "bataye", "bawajood", "beech", "bhej", "bheji", "bhejo", "bhi", "bhool", "bina", "chahiye", "chahta", "chal", "chuka", "daala", "dekhna", "dhundh", "di", "dikh",
    "dikha", "din", "diya", "do", "dobara", "dono", "doosre", "down", "e", "ek", "fas", "galat", "galti", "gaya", "gaye", "gayi", "ghante", "hafte", "hai", "hi",
    "hisab", "ho", "hoga", "hogi", "hone", "honge", "hota", "hoti", "hu", "hua", "hue", "hui", "is", "iska", "iske", "jaldi", "jana", "jitna", "jo", "ka",
    "kaam", "kab", "kaha", "kahi", "kaise", "kal", "kam", "kar", "kare", "karenge", "karna", "karne", "karni", "karo", "karte", "karu", "karwani", "kat", "kata", "kaun",
    "kaunse", "kaunsi", "ke", "kho", "khud", "khul", "ki", "kis", "kisi", "kitna", "kitne", "kiya", "kiye", "ko", "koi", "kuch", "kya", "kyu", "kyunki", "laga",
    "lagega", "lagegi", "lagta", "lagti", "li", "liya", "liye", "maang", "mahina", "mahine", "maine", "mein", "mera", "mere", "mil", "mila", "milega", "milegi", "mili", "milta",
    "mujhe", "na", "naam", "nach", "nahi", "naya", "ne", "nikal", "nikalna", "pa", "padega", "paisa", "paise", "par", "pareshaan", "pata", "pe", "pehle", "phir", "poore",
    "properly", "purana", "purane", "purani", "raha", "rahi", "re", "rehta", "saal", "sab", "sahi", "sakta", "sakte", "samajh", "sath", "se", "shayad", "tak", "tha", "thi",
    "thoda", "turant", "uska", "wajah", "wala", "wapas", "ya", "ye", "zyada"
}
import json

# Save Hindi words to JSON
with open("hindi_words.json", "w", encoding="utf-8") as f:
    json.dump(list(hindi_words), f, ensure_ascii=False, indent=2)

print("Hindi words saved to hindi_words.json")
