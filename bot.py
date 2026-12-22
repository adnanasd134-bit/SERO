import asyncio
import os
import threading
import requests
from flask import Flask
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove

API_ID = int(os.environ.get("API_ID", 0))
API_HASH = os.environ.get("API_HASH", "")
MAKER_BOT_TOKEN = os.environ.get("BOT_TOKEN", "")

SOURCE_REPO = "https://github." + "com/adnanasd134-bit/mysource"
RENDER_API = "https://api.render." + "com/v1"

DEV_URL = "https://t." + "me/SERO_0090"

web_app = Flask(__name__)
@web_app.route('/')
def home():
    return "Maker Bot is Running!"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    web_app.run(host="0.0.0.0", port=port)

loop = asyncio.new_event_loop()
asyncio.set_event_loop(loop)
app = Client("render_maker", api_id=API_ID, api_hash=API_HASH, bot_token=MAKER_BOT_TOKEN)
user_steps = {}

def main_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🚀 تنصيب السورس الآن", callback_data="start_install")],
        [
            InlineKeyboardButton("👤 معلوماتي", callback_data="my_info"),
            InlineKeyboardButton("📖 طريقة التنصيب", callback_data="help_render")
        ],
        [InlineKeyboardButton("👨‍💻 المطور", url=DEV_URL)]
    ])

def cancel_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("❌ إلغاء العملية", callback_data="cancel_install")]
    ])

@app.on_message(filters.command("start"))
async def start(client, message):
    user_steps.pop(message.from_user.id, None)
    clean_msg = await message.reply("⏳", reply_markup=ReplyKeyboardRemove())
    await clean_msg.delete()
    await message.reply(
        f"أهلاً بك يا {message.from_user.mention} في **مصنع السورس**! ✨\n\n"
        "يمكنك من هنا تنصيب سورسك مجاناً وبشكل آلي بالكامل على منصة Render خلال دقائق.\n\n"
        "اختر من الأزرار بالأسفل للبدء:",
        reply_markup=main_keyboard()
    )
@app.on_callback_query()
async def callbacks(client, query):
    user_id = query.from_user.id
    data = query.data

    if data == "start_install":
        user_steps[user_id] = {"step": "render_key"}
        await query.message.edit(
            "**الخطوة 1 من 3:** 🔑\n\n"
            "أرسل الآن مفتاح **Render API Key** الخاص بحسابك:\n"
            "*(استخرجه من: Account Settings -> API Keys -> Create API Key)*",
            reply_markup=cancel_keyboard()
        )

    elif data == "my_info":
        await query.answer("جاري جلب معلوماتك...")
        user = query.from_user
        chat_info = await client.get_chat(user_id)
        bio = chat_info.bio if chat_info.bio else "لا توجد نبذة"
        username = f"@{user.username}" if user.username else "لا يوجد معرّف"
        
        caption = (
            f"👤 **بطاقة معلوماتك الشخصية:**\n\n"
            f"• **الاسم:** {user.first_name}\n"
            f"• **المعرّف:** {username}\n"
            f"• **الآيدي:** `{user_id}`\n"
            f"• **النبذة:** {bio}"
        )
        
        back_btn = InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع للقائمة الرئيسية", callback_data="new_home")]])
        
        photos = [p async for p in client.get_chat_photos(user_id, limit=1)]
        await query.message.delete()
        if photos:
            await client.send_photo(user_id, photo=photos[0].file_id, caption=caption, reply_markup=back_btn)
        else:
            await client.send_message(user_id, text=caption, reply_markup=back_btn)

    elif data == "help_render":
        await query.message.edit(
            "📖 **طريقة استخراج مفتاح Render API:**\n\n"
            "1. سجّل الدخول إلى حسابك في منصة Render.\n"
            "2. اضغط على صورة حسابك في الأعلى ثم اختر **Account Settings**.\n"
            "3. من القائمة اختر **API Keys**.\n"
            "4. اضغط على **Create API Key** واكتب أي اسم ثم انسخ الكود.\n"
            "5. ارجع إلى هنا واضغط على **🚀 تنصيب السورس الآن** وأرسله.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🚀 تنصيب السورس الآن", callback_data="start_install")],
                [InlineKeyboardButton("🔙 رجوع", callback_data="back_home")]
            ])
        )

    elif data in ("cancel_install", "back_home"):
        user_steps.pop(user_id, None)
        await query.message.edit(
            f"أهلاً بك يا {query.from_user.mention} في **مصنع السورس**! ✨\n\n"
            "اختر من الأزرار بالأسفل للبدء:",
            reply_markup=main_keyboard()
        )

    elif data == "new_home":
        await query.message.delete()
        await client.send_message(
            user_id,
            f"أهلاً بك يا {query.from_user.mention} في **مصنع السورس**! ✨\n\n"
            "اختر من الأزرار بالأسفل للبدء:",
            reply_markup=main_keyboard()
        )

@app.on_message(filters.text & filters.private)
async def handle_inputs(client, message):
    user_id = message.from_user.id
    if user_id not in user_steps:
        return

    step = user_steps[user_id]["step"]
    text = message.text.strip()

    if step == "render_key":
        headers = {"Authorization": f"Bearer {text}", "Accept": "application/json"}
        res = requests.get(f"{RENDER_API}/owners", headers=headers)
        if res.status_code != 200 or not res.json():
            await message.reply("❌ مفتاح Render API غير صحيح أو منتهي الصلاحية. حاول مرة أخرى:", reply_markup=cancel_keyboard())
            return
        
        owner_id = res.json()[0]["owner"]["id"]
        user_steps[user_id]["render_key"] = text
        user_steps[user_id]["owner_id"] = owner_id
        user_steps[user_id]["step"] = "session"
        await message.reply(
            "✅ تم التحقق من حساب Render بنجاح!\n\n"
            "**الخطوة 2 من 3:** 🔐\n"
            "أرسل الآن كود الجلسة (**STRING_SESSION**):",
            reply_markup=cancel_keyboard()
        )

    elif step == "session":
        user_steps[user_id]["session"] = text
        user_steps[user_id]["step"] = "bot_token"
        await message.reply(
            "**الخطوة 3 من 3:** 🤖\n"
            "أرسل الآن توكن البوت المساعد (**BOT_TOKEN**):",
            reply_markup=cancel_keyboard()
        )

    elif step == "bot_token":
        data = user_steps.pop(user_id)
        wait_msg = await message.reply("⏳ جاري إنشاء السيرفر وتنصيب السورس على حسابك في Render...")

        headers = {
            "Authorization": f"Bearer {data['render_key']}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

        payload = {
            "type": "web_service",
            "name": f"userbot-{user_id}",
            "ownerId": data["owner_id"],
            "repo": SOURCE_REPO,
            "autoDeploy": "yes",
            "branch": "master",
            "serviceDetails": {
                "env": "python",
                "plan": "free",
                "region": "frankfurt",
                "envSpecificDetails": {
                    "buildCommand": "pip install -r requirements.txt",
                    "startCommand": "python3 source.py"
                }
            },
            "envVars": [
                {"key": "APP_ID", "value": str(API_ID)},
                {"key": "API_HASH", "value": API_HASH},
                {"key": "STRING_SESSION", "value": data["session"]},
                {"key": "BOT_TOKEN", "value": text}
            ]
        }

        response = requests.post(f"{RENDER_API}/services", json=payload, headers=headers)

        if response.status_code in (200, 201):
            await wait_msg.edit(
                "🎉 **تم بدء تنصيب سورسك بنجاح على Render!**\n\n"
                "سيستغرق بناء وتشغيل السورس حوالي **3 إلى 5 دقائق**، وبعدها ستصلك رسالة التفعيل في تيليجرام.",
                reply_markup=main_keyboard()
            )
        else:
            await wait_msg.edit(f"❌ حدث خطأ أثناء الإنشاء من Render:\n`{response.text}`", reply_markup=main_keyboard())

if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    app.run()
