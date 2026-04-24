import os
import yt_dlp
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

BOT_TOKEN = os.environ.get("BOT_TOKEN")
DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

user_searches = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Salom! Men musiqa va video bot!\n\n"
        "🎵 Musiqa olish — qo'shiq nomini yozing\n"
        "🎬 Video olish — /video + nom yozing\n\n"
        "Misol: Dilnoza Yusupova\n"
        "Misol: /video Avicii Wake Me Up"
    )

async def search_music(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.message.text.strip()
    msg = await update.message.reply_text("🔍 Qidirilmoqda...")

    try:
        ydl_opts = {
            "quiet": True,
            "default_search": "ytsearch10",
            "noplaylist": True,
            "extract_flat": True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            results = ydl.extract_info(query, download=False)
            entries = results.get("entries", [])[:10]

        if not entries:
            await msg.edit_text("❌ Hech narsa topilmadi.")
            return

        user_searches[update.effective_user.id] = {"entries": entries, "type": "music"}

        keyboard = []
        text = "🎵 Quyidagilardan birini tanlang:\n\n"
        for i, entry in enumerate(entries, 1):
            title = entry.get("title", "Noma'lum")[:50]
            duration = entry.get("duration", 0)
            mins = duration // 60
            secs = duration % 60
            text += f"{i}. {title} ({mins}:{secs:02d})\n"
            keyboard.append([InlineKeyboardButton(f"{i}. {title[:35]}", callback_data=f"music_{i-1}")])

        reply_markup = InlineKeyboardMarkup(keyboard)
        await msg.edit_text(text, reply_markup=reply_markup)

    except Exception as e:
        await msg.edit_text("❌ Xatolik yuz berdi. Qayta urinib ko'ring.")

async def search_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = " ".join(context.args)
    if not query:
        await update.message.reply_text("📝 Misol: /video Avicii Wake Me Up")
        return

    msg = await update.message.reply_text("🔍 Qidirilmoqda...")

    try:
        ydl_opts = {
            "quiet": True,
            "default_search": "ytsearch10",
            "noplaylist": True,
            "extract_flat": True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            results = ydl.extract_info(query, download=False)
            entries = results.get("entries", [])[:10]

        if not entries:
            await msg.edit_text("❌ Hech narsa topilmadi.")
            return

        user_searches[update.effective_user.id] = {"entries": entries, "type": "video"}

        keyboard = []
        text = "🎬 Quyidagilardan birini tanlang:\n\n"
        for i, entry in enumerate(entries, 1):
            title = entry.get("title", "Noma'lum")[:50]
            duration = entry.get("duration", 0)
            mins = duration // 60
            secs = duration % 60
            text += f"{i}. {title} ({mins}:{secs:02d})\n"
            keyboard.append([InlineKeyboardButton(f"{i}. {title[:35]}", callback_data=f"video_{i-1}")])

        reply_markup = InlineKeyboardMarkup(keyboard)
        await msg.edit_text(text, reply_markup=reply_markup)

    except Exception as e:
        await msg.edit_text("❌ Xatolik yuz berdi. Qayta urinib ko'ring.")

async def handle_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data
    media_type, index = data.split("_")
    index = int(index)

    user_id = query.from_user.id
    if user_id not in user_searches:
        await query.edit_message_text("❌ Qidiruv eskirdi. Qayta qidiring.")
        return

    entry = user_searches[user_id]["entries"][index]
    url = entry.get("url") or entry.get("webpage_url") or f"https://youtube.com/watch?v={entry.get('id')}"
    title = entry.get("title", "Qo'shiq")

    await query.edit_message_text(f"⬇️ Yuklanmoqda: {title}\nKuting...")

    try:
        if media_type == "music":
            ydl_opts = {
                "format": "bestaudio/best",
                "outtmpl": f"{DOWNLOAD_DIR}/%(title)s.%(ext)s",
                "postprocessors": [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }],
                "quiet": True,
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = ydl.prepare_filename(info).rsplit(".", 1)[0] + ".mp3"

            await query.edit_message_text(f"📤 Yuborilmoqda: {title}")
            with open(filename, "rb") as f:
                await query.message.reply_audio(
                    audio=f,
                    title=title,
                    performer=entry.get("uploader", "")
                )
            os.remove(filename)

        elif media_type == "video":
            ydl_opts = {
                "format": "best[ext=mp4][filesize<50M]/best[ext=mp4]/best",
                "outtmpl": f"{DOWNLOAD_DIR}/%(title)s.%(ext)s",
                "quiet": True,
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = ydl.prepare_filename(info)

            await query.edit_message_text(f"📤 Yuborilmoqda: {title}")
            with open(filename, "rb") as f:
                await query.message.reply_video(
                    video=f,
                    caption=title
                )
            os.remove(filename)

        await query.delete_message()

    except Exception as e:
        await query.edit_message_text("❌ Xatolik yuz berdi. Qayta urinib ko'ring.")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("video", search_video))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, search_music))
    app.add_handler(CallbackQueryHandler(handle_choice))
    print("Bot ishga tushdi!")
    app.run_polling()

if __name__ == "__main__":
    main()
