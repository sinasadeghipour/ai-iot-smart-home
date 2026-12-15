import telebot
import requests
import os
from dotenv import load_dotenv
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
BASE_URL = "http://127.0.0.1:8000"
API_URL = f"{BASE_URL}/api"

if not TOKEN:
    print("❌ Error: TELEGRAM_BOT_TOKEN not found!")
    exit()

bot = telebot.TeleBot(TOKEN)

# In-memory storage for user language preferences
# Format: {chat_id: 'fa' or 'en'}
user_languages = {}

# Translation dictionary
TRANS = {
    "fa": {
        "welcome": "👋 سلام! به پنل هوشمند خوش آمدید.\n\n📸 **نکته:** هر عکسی بفرستید تحلیل میشود!\n\nزبان فعلی: فارسی 🇮🇷",
        "btn_services": "💡 خدمات هوشمند",
        "btn_status": "📊 وضعیت کلی",
        "btn_photo": "📸 آخرین عکس گالری",
        "btn_about": "ℹ️ درباره",
        "btn_lang": "🇺🇸 Switch to English",
        "btn_jump": " انتقال به پایین ",
        "lamp_1": "🍳 آشپزخانه",
        "lamp_2": "🛋 پذیرایی",
        "lamp_3": "🛏 اتاق خواب",
        "flash": "🚨 فلاشر",
        "all_on": "☀️ همه روشن",
        "all_off": "🌑 همه خاموش",
        "back": "🔙 بازگشت به خانه",
        "services_title": "💡 **پنل خدمات**",
        "home_title": "🏠 **منوی اصلی**",
        "analyzing": "👀 در حال دریافت و تحلیل تصویر...",
        "wait": "⏳ لطفا صبر کنید...",
        "status_title": "📊 **وضعیت فعلی:**",
        "on": "✅ روشن",
        "off": "❌ خاموش",
        "changed": "تغییر کرد",
        "turned_on": "روشن شد ✅",
        "turned_off": "خاموش شد ❌",
        "error": "❌ خطا",
        "photo_cap": "📸 آخرین تصویر گالری",
        "no_photo": "❌ عکسی موجود نیست",
        "about_txt": "🤖 پروژه IoT + AI\n تیم ما :\n @NotMoreSina\n @Pouyan_ja\n @AmirAli_gret",
        "all_on_done": "✅ تمام لامپ‌ها روشن شدند.",
        "all_off_done": "✅ تمام دستگاه‌ها خاموش شدند.",
        "ai_result": "🎯 دستور: {intent}\n✋ ژست: {gesture}\n\n✅ نتیجه: **{device} {status}**",
        "ai_fail": "❌ متوجه نشدم.\nژست: {gesture}",
        "all_lamps": "همه لامپ‌ها",
        "all_devices": "کل خانه"
    },
    "en": {
        "welcome": "👋 Hello! Welcome to Smart Home Panel.\n\n📸 **Note:** Send any photo for AI analysis!\n\nCurrent Language: English 🇺🇸",
        "btn_services": "💡 Smart Services",
        "btn_status": "📊 Global Status",
        "btn_photo": "📸 Latest Photo",
        "btn_about": "ℹ️ About",
        "btn_lang": "🇮🇷 تغییر به فارسی",
        "btn_jump": " Jump to Bottom ",
        "lamp_1": "🍳 Kitchen",
        "lamp_2": "🛋 Living Room",
        "lamp_3": "🛏 Bedroom",
        "flash": "🚨 Flasher",
        "all_on": "☀️ All ON",
        "all_off": "🌑 All OFF",
        "back": "🔙 Back to Home",
        "services_title": "💡 **Services Panel**",
        "home_title": "🏠 **Main Menu**",
        "analyzing": "👀 Receiving & Analyzing Image...",
        "wait": "⏳ Please wait...",
        "status_title": "📊 **Current Status:**",
        "on": "✅ ON",
        "off": "❌ OFF",
        "changed": "Changed",
        "turned_on": "Turned ON ✅",
        "turned_off": "Turned OFF ❌",
        "error": "❌ Error",
        "photo_cap": "📸 Latest Gallery Photo",
        "no_photo": "❌ No photo available",
        "about_txt": "🤖 IoT + AI Project\n Our Team :\n @NotMoreSina\n @Pouyan_ja\n @AmirAli_gret  ",
        "all_on_done": "✅ All lamps turned ON.",
        "all_off_done": "✅ All devices turned OFF.",
        "ai_result": "🎯 Intent: {intent}\n✋ Gesture: {gesture}\n\n✅ Result: **{device} {status}**",
        "ai_fail": "❌ Could not understand.\nGesture: {gesture}",
        "all_lamps": "All Lamps",
        "all_devices": "Whole House"
    }
}

# Map internal device keys to translation keys
DEVICE_KEYS = {
    "lamp_1": "lamp_1", "lamp_2": "lamp_2", "lamp_3": "lamp_3", "flash": "flash",
    "all_lamps": "all_lamps", "all_devices": "all_devices"
}

# Helper function to get localized text based on user language
def t(chat_id, key):
    lang = user_languages.get(chat_id, 'fa')  # Default to Persian
    return TRANS[lang].get(key, key)

# --- Fail-Safe Status Check ---
def get_real_status(device_key):
    try:
        res = requests.get(f"{API_URL}/devices/status")
        if res.status_code == 200:
            data = res.json()
            return data.get(device_key)
    except:
        return None
    return None


# Keyboards

def main_menu_keyboard(chat_id):
    markup = InlineKeyboardMarkup()
    markup.row_width = 2
    
    markup.add(InlineKeyboardButton(t(chat_id, "btn_services"), callback_data="goto_services"))
    markup.add(
        InlineKeyboardButton(t(chat_id, "btn_status"), callback_data="check_status"),
        InlineKeyboardButton(t(chat_id, "btn_photo"), callback_data="get_photo")
    )
    markup.add(
        InlineKeyboardButton(t(chat_id, "btn_about"), callback_data="about_project"),
        InlineKeyboardButton(t(chat_id, "btn_lang"), callback_data="toggle_language")  # Language toggle button
    )
    markup.add(InlineKeyboardButton(t(chat_id, "btn_jump"), callback_data="jump_to_bottom"))
    return markup

def services_menu_keyboard(chat_id):
    markup = InlineKeyboardMarkup()
    markup.row_width = 2
    
    markup.add(
        InlineKeyboardButton(t(chat_id, "lamp_1"), callback_data="lamp_1"),
        InlineKeyboardButton(t(chat_id, "lamp_2"), callback_data="lamp_2")
    )
    markup.add(
        InlineKeyboardButton(t(chat_id, "lamp_3"), callback_data="lamp_3"),
        InlineKeyboardButton(t(chat_id, "flash"), callback_data="flash")
    )
    markup.add(
        InlineKeyboardButton(t(chat_id, "all_on"), callback_data="master_on"),
        InlineKeyboardButton(t(chat_id, "all_off"), callback_data="master_off")
    )
    markup.add(InlineKeyboardButton(t(chat_id, "back"), callback_data="goto_home"))
    markup.add(InlineKeyboardButton(t(chat_id, "btn_jump"), callback_data="jump_to_bottom_services"))
    return markup


@bot.message_handler(commands=['start'])
def send_welcome(message):
    chat_id = message.chat.id
    if chat_id not in user_languages: user_languages[chat_id] = 'fa'  # Default language
    bot.reply_to(message, t(chat_id, "welcome"), reply_markup=main_menu_keyboard(chat_id))

# --- Vision AI ---
@bot.message_handler(content_types=['photo'])
def handle_user_photo(message):
    cid = message.chat.id
    bot.reply_to(message, t(cid, "analyzing"))
    try:
        file_info = bot.get_file(message.photo[-1].file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        files = {'file': ('telegram_upload.jpg', downloaded_file, 'image/jpeg')}
        
        res = requests.post(f"{API_URL}/command/image", files=files)
        
        if res.status_code == 200:
            data = res.json()
            intent = data.get("intent", "none")
            gesture = data.get("gesture", "unknown")
            device = data.get("device", "none")
            action = data.get("action", "none")

            if intent == "none" or device == "none":
                bot.reply_to(message, t(cid, "ai_fail").format(gesture=gesture))
            else:
                # Translate device name
                tr_key = DEVICE_KEYS.get(device, device)
                dev_name = t(cid, tr_key)

                # Translate device status
                status_text = t(cid, "changed")
                if action == "on": status_text = t(cid, "turned_on")
                elif action == "off": status_text = t(cid, "turned_off")
                else:
                    real_state = get_real_status(device)
                    if real_state is True: status_text = t(cid, "turned_on")
                    elif real_state is False: status_text = t(cid, "turned_off")

                res_txt = t(cid, "ai_result").format(intent=intent, gesture=gesture, device=dev_name, status=status_text)
                bot.reply_to(message, res_txt)
        else:
            bot.reply_to(message, t(cid, "error"))
    except Exception as e:
        bot.reply_to(message, f"❌ {e}")

# --- Callbacks ---
@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):
    action = call.data
    cid = call.message.chat.id
    mid = call.message.message_id

    # Toggle language
    if action == "toggle_language":
        curr = user_languages.get(cid, 'fa')
        new_lang = 'en' if curr == 'fa' else 'fa'
        user_languages[cid] = new_lang
        
        # Refresh menu with the newly selected language
        bot.answer_callback_query(call.id, "Language Changed / زبان تغییر کرد")
        bot.edit_message_text(
            chat_id=cid, message_id=mid,
            text=t(cid, "welcome"),
            reply_markup=main_menu_keyboard(cid)
        )
        return

    # Jump to bottom
    if action == "jump_to_bottom":
        bot.answer_callback_query(call.id, "⬇️")
        bot.delete_message(cid, mid)
        bot.send_message(cid, t(cid, "home_title"), reply_markup=main_menu_keyboard(cid))
        return
    if action == "jump_to_bottom_services":
        bot.answer_callback_query(call.id, "⬇️")
        bot.delete_message(cid, mid)
        bot.send_message(cid, t(cid, "services_title"), reply_markup=services_menu_keyboard(cid))
        return

    # Navigation
    if action == "goto_services":
        bot.edit_message_text(chat_id=cid, message_id=mid, text=t(cid, "services_title"), reply_markup=services_menu_keyboard(cid))
    elif action == "goto_home":
        bot.edit_message_text(chat_id=cid, message_id=mid, text=t(cid, "home_title"), reply_markup=main_menu_keyboard(cid))
    elif action == "about_project":
        bot.answer_callback_query(call.id, "Info", show_alert=True)
        bot.send_message(cid, t(cid, "about_txt"))

    # Latest photo
    elif action == "get_photo":
        bot.answer_callback_query(call.id, t(cid, "wait"))
        try:
            res = requests.get(f"{API_URL}/camera/latest")
            if res.status_code == 200:
                data = res.json()
                if data.get("url"):
                    img_res = requests.get(f"{BASE_URL}{data['url']}")
                    bot.send_photo(cid, img_res.content, caption=t(cid, "photo_cap"))
                else:
                    bot.send_message(cid, t(cid, "no_photo"))
        except: pass

    # Global device status
    elif action == "check_status":
        bot.answer_callback_query(call.id, t(cid, "wait"))
        try:
            res = requests.get(f"{API_URL}/devices/status")
            if res.status_code == 200:
                d = res.json()
                on_t = t(cid, "on")
                off_t = t(cid, "off")
                msg = f"{t(cid, 'status_title')}\n\n"
                msg += f"{t(cid, 'lamp_1')}: {on_t if d['lamp_1'] else off_t}\n"
                msg += f"{t(cid, 'lamp_2')}: {on_t if d['lamp_2'] else off_t}\n"
                msg += f"{t(cid, 'lamp_3')}: {on_t if d['lamp_3'] else off_t}\n"
                msg += f"{t(cid, 'flash')}: {on_t if d['flash'] else off_t}"
                bot.send_message(cid, msg)
        except: pass

    # Group control
    elif action in ["master_on", "master_off"]:
        cmd = "همه لامپ ها را روشن کن" if action == "master_on" else "همه را خاموش کن"
        bot.answer_callback_query(call.id, t(cid, "wait"))
        requests.post(f"{API_URL}/command/text", json={"text": cmd})
        msg = t(cid, "all_on_done") if action == "master_on" else t(cid, "all_off_done")
        bot.send_message(cid, msg)

    # Single device control
    elif action in DEVICE_KEYS:
        dev_key = action
        dev_name = t(cid, DEVICE_KEYS[dev_key])
        bot.answer_callback_query(call.id, f"⏳ {dev_name}...")
        
        try:
            res = requests.post(f"{API_URL}/command/text", json={"text": f"تغییر وضعیت {dev_key}"})
            final_text = t(cid, "changed")

            if res.status_code == 200:
                data = res.json()
                act = data.get("action")
                
                if act == "on": final_text = t(cid, "turned_on")
                elif act == "off": final_text = t(cid, "turned_off")
                else:
                    real_state = get_real_status(dev_key)
                    if real_state is True: final_text = t(cid, "turned_on")
                    elif real_state is False: final_text = t(cid, "turned_off")
            
            bot.send_message(cid, f"{dev_name} {final_text}")

        except Exception as e:
            bot.send_message(cid, f"❌ {e}")

print("🤖 Bot is ready...")
bot.infinity_polling()