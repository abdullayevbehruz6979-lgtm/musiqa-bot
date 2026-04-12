import os
import yt_dlp
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

BOT_TOKEN = "8640837187:AAFkfg2EG8jk4cTxBaqoEnoL98NuVJoMzKk"
cache = {}

async def start(update, context):
    await update.message.reply_text("Salom! Musiqa nomini yozing yoki YouTube/TikTok link yuboring!")

async def text_handler(update, context):
    text = update.message.text
    user_id = update.effective_user.id
    if any(x in text for x in ["youtube.com", "youtu.be", "tiktok.com", "instagram.com"]):
        msg = await update.message.reply_text("Link tekshirilmoqda...")
        try:
            with yt_dlp.YoutubeDL({"quiet": True}) as ydl:
                info = ydl.extract_info(text, download=False)
                title = info.get("title", "Video")[:50]
            cache[user_id] = [{"url": text, "title": title, "id": info.get("id", "tmp")}]  
            kb = [[InlineKeyboardButton("Audio MP3", callback_data="a_0"), InlineKeyboardButton("Video", callback_data="v_0")]]
            await msg.edit_text(f"✅ {title}", reply_markup=InlineKeyboardMarkup(kb))
        except Exception as e:
            await msg.edit_text(f"Xatolik: {e}")
        return
    msg = await update.message.reply_text("Qidirilmoqda...")
    try:
        with yt_dlp.YoutubeDL({"quiet": True, "extract_flat": True}) as ydl:
            result = ydl.extract_info(f"ytsearch6:{text}", download=False)
            entries = result.get("entries", [])
        if not entries:
            await msg.edit_text("Topilmadi!")
            return
        cache[user_id] = entries[:6]
        kb = []
        for i, e in enumerate(entries[:6]):
            title = e.get("title", "?")[:35]
            d = e.get("duration", 0) or 0
            ts = f"{int(d)//60}:{int(d)%60:02d}" if d else ""
            kb.append([InlineKeyboardButton(f"🎵 {title} {ts}", callback_data=f"a_{i}"), InlineKeyboardButton("🎬", callback_data=f"v_{i}")])
        await msg.edit_text("Natijalar:", reply_markup=InlineKeyboardMarkup(kb))
    except Exception as e:
        await msg.edit_text(f"Xatolik: {e}")

async def button_handler(update, context):
    q = update.callback_query
    await q.answer()
    user_id = q.from_user.id
    entries = cache.get(user_id, [])
    if not entries:
        await q.edit_message_text("Qayta qidiring!")
        return
    d = q.data
    idx = int(d.split("_")[1])
    e = entries[idx]
    url = e.get("url") or f"https://youtube.com/watch?v={e.get('id', '')}"
    title = e.get("title", "?")[:50]
    if d.startswith("a_"):
        await q.edit_message_text(f"Audio yuklanmoqda: {title}")
        try:
            opts = {"format": "bestaudio/best", "outtmpl": "%(id)s.%(ext)s", "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}], "quiet": True}
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                fn = f"{info['id']}.mp3"
            if os.path.exists(fn):
                with open(fn, "rb") as f:
                    await context.bot.send_audio(chat_id=q.message.chat_id, audio=f, title=title)
                os.remove(fn)
                await q.edit_message_text(f"Yuborildi: {title}")
        except Exception as ex:
            await q.edit_message_text(f"Xatolik: {ex}")
    elif d.startswith("v_"):
        await q.edit_message_text(f"Video yuklanmoqda: {title}")
        try:
            opts = {"format": "best[height<=720]/best", "outtmpl": "%{id}s.%(ext)s", "quiet": True}
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                fn = f"{info['id']}.{info['ext']}"
            if os.path.exists(fn):
                with open(fn, "rb") as f:
                    await context.bot.send_video(chat_id=q.message.chat_id, video=f, caption=title)
                os.remove(fn)
                await q.edit_message_text(f"Video yuborildi: {title}")
        except Exception as ex:
            await q.edit_message_text(f"Xatolik: {ex}")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
    app.add_handler(CallbackQueryHandler(button_handler))
    print("Bot ishga tushdi!")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()