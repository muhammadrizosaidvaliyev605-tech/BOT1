import telebot
from telebot import types
from pymongo import MongoClient
from flask import Flask
import threading

# =========================
# BOT TOKEN
# =========================
TOKEN = "8589744211:AAEW-Vj4hu-mqADXwWNs2q-cJf1i1Cd8zKE"
bot = telebot.TeleBot(TOKEN)

# =========================
# KANALLAR
# =========================
CHANNELS = ["@Ezapal"]  # o'z kanalingizni yozing

# =========================
# MONGO DB
# =========================
MONGO_URL = "mongodb+srv://onlainmagazins:rizo1234@onlainmagazins.rzfa3sg.mongodb.net/?appName=onlainmagazins"
client = MongoClient(MONGO_URL)
db = client["kinochi_bot"]
collection = db["media"]  # video va rasmlar uchun

# =========================
# OBUNA TEKSHIRISH
# =========================
def check_user(user_id):
    for ch in CHANNELS:
        try:
            status = bot.get_chat_member(ch, user_id).status
            if status in ['left', 'kicked']:
                return False
        except:
            return False
    return True

# =========================
# KANAL POSTINI SAQLASH (VIDEO VA RASM)
# =========================
@bot.channel_post_handler(content_types=["video", "photo"])
def handle_channel_post(message):
    file_id = None
    content_type = message.content_type

    if content_type == "video":
        file_id = message.video.file_id
    elif content_type == "photo":
        file_id = message.photo[-1].file_id  # eng yuqori sifatli rasm

    if file_id:
        caption = message.caption if message.caption else ""
        try:
            # MongoDB ga saqlash
            collection.insert_one({
                "file_id": file_id,
                "caption": caption,
                "type": content_type
            })
            print(f"{content_type.upper()} saqlandi ✅ Caption: {caption}")
        except Exception as e:
            print("MongoDB ga saqlashda xato:", e)

# =========================
# OBUNA BO'LISH UCHUN
# =========================
def ask_to_subscribe(chat_id):
    markup = types.InlineKeyboardMarkup()
    
    for ch in CHANNELS:
        markup.add(
            types.InlineKeyboardButton(
                text=ch,
                url=f"https://t.me/{ch.replace('@','')}"
            )
        )

    markup.add(types.InlineKeyboardButton("✅ Tekshirish", callback_data="check"))
    bot.send_message(
        chat_id,
        "Botdan foydalanish uchun kanalga obuna bo‘ling:",
        reply_markup=markup
    )

# =========================
# START
# =========================
@bot.message_handler(commands=['start'])
def start(message):
    if check_user(message.from_user.id):
        bot.send_message(message.chat.id, "✅ Botdan foydalanishingiz mumkin!\nKod yuboring.")
    else:
        ask_to_subscribe(message.chat.id)

# =========================
# TEKSHIRISH TUGMASI
# =========================
@bot.callback_query_handler(func=lambda call: call.data == "check")
def check_callback(call):
    if check_user(call.from_user.id):
        bot.answer_callback_query(call.id, "Tasdiqlandi!")
        bot.send_message(call.message.chat.id, "✅ Endi kod yuboring.")
    else:
        bot.answer_callback_query(call.id, "Hali obuna bo‘lmagansiz!", show_alert=True)

# =========================
# KOD QABUL QILISH (VIDEO VA RASM)
# =========================
@bot.message_handler(func=lambda message: True)
def all_messages(message):
    if not check_user(message.from_user.id):
        ask_to_subscribe(message.chat.id)
        return

    if message.text and message.text.isdigit():
        media = collection.find_one({
    "caption": {"$regex": f"{message.text}", "$options": "i"} 
})

        if media:
            if media.get("type") == "video":
                bot.send_video(message.chat.id, media["file_id"], caption=media["caption"])
            elif media.get("type") == "photo":
                bot.send_photo(message.chat.id, media["file_id"], caption=media["caption"])
        else:
            bot.send_message(message.chat.id, "❌ Bunday kod topilmadi.")
    else:
        bot.send_message(message.chat.id, "❗ Faqat raqam yuboring")

# =========================
# FLASK SERVER
# =========================
app = Flask(__name__)

@app.route("/", methods=["GET"])
def home():
    return "Bot ishlayapti ✅", 200

def run_bot():
    bot.polling(non_stop=True)

if __name__ == "__main__":
    threading.Thread(target=run_bot).start()
    app.run(host="0.0.0.0", port=5000)