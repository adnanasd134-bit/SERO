import asyncio

import threading
import requests
from flask import Flask
from pyrogram import Client, filters

API_ID = int(os.environ.get("API_ID", 0))
API_HASH = os.environ.get("API_HASH", "")
MAKER_BOT_TOKEN = os.environ.get("BOT_TOKEN", "")

SOURCE_REPO = "https://github." + "com/adnanasd134-bit/mysource"
RENDER_API = "https://api.render." + "com/v1"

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

app = Client("render_maker", api_id=API_ID, api_hash=API_HASH, bot_token=MAKER_BOT_TOKEN)
user_steps = {}

@app.on_message(filters.command("start"))
async def start(client, message):
    await message.reply(
        "أهلاً بك في بوت تنصيب السورس على منصة Render!\n\n"
        "لتنصيب سورسك مجاناً وبشكل تلقائي، أرسل الأمر /install"
    )

@app.on_message(filters.command("install"))
async def install_cmd(client, message):
    user_id = message.from_user.id
    user_steps[user_id] = {"step": "render_key"}
    await message.reply(
        "**الخطوة 1 من 3:**\n"
        "أرسل الآن مفتاح **Render API Key** الخاص بحسابك:\n"
        "*(استخرجه من: Account Settings -> API Keys -> Create API Key)*"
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
            await message.reply("❌ مفتاح Render API غير صحيح أو منتهي الصلاحية. حاول مرة أخرى:")
            return
        
        owner_id = res.json()[0]["owner"]["id"]
        user_steps[user_id]["render_key"] = text
        user_steps[user_id]["owner_id"] = owner_id
        user_steps[user_id]["step"] = "session"
        await message.reply("✅ تم التحقق من حساب Render!\n\n**الخطوة 2 من 3:**\nأرسل الآن كود الجلسة (**STRING_SESSION**):")

    elif step == "session":
        user_steps[user_id]["session"] = text
        user_steps[user_id]["step"] = "bot_token"
        await message.reply("**الخطوة 3 من 3:**\nأرسل الآن توكن البوت المساعد (**BOT_TOKEN**):")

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
                "سيستغرق بناء وتشغيل السورس حوالي **3 إلى 5 دقائق**، وبعدها ستصلك رسالة التفعيل في تيليجرام."
            )
        else:
            await wait_msg.edit(f"❌ حدث خطأ أثناء الإنشاء من Render:\n`{response.text}`")
if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    app.run()

