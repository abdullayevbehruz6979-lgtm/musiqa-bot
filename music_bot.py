import os,yt_dlp
from telegram import Update,InlineKeyboardButton,InlineKeyboardMarkup
from telegram.ext import Application,CommandHandler,MessageHandler,CallbackQueryHandler,filters

BOT_TOKEN = "8640837187:AAFkfg2EG8jk4cTxBaqoEnoL98NuVJoMzKk"
cache = {}
HOME = "/data/data/com.termux/files/home"

async def start(u,c):
    await u.message.reply_text("Salom! Musiqa nomini yozing yoki YouTube/TikTok link yuboring!")

async def text_handler(u,c):
    q = u.message.text
    uid = u.effective_user.id
    msg = await u.message.reply_text("Qidirilmoqda...")
    try:
        if q.startswith("http"):
            cache[uid] = [{"url":q,"title":"Video","id":"tmp"}]
            kb = [[InlineKeyboardButton("Audio yukla",callback_data="a_0"),InlineKeyboardButton("Video yukla",callback_data="v_0")]]
            await msg.edit_text("Link topildi! Nimani yuklaymiz?",reply_markup=InlineKeyboardMarkup(kb))
            return
        with yt_dlp.YoutubeDL({"quiet":True,"extract_flat":True}) as ydl:
            r = ydl.extract_info(f"ytsearch6:{q}",download=False)
            entries = r.get("entries",[])
        if not entries:
            await msg.edit_text("Topilmadi!")
            return
        cache[uid] = entries[:6]
        kb = []
        for i,e in enumerate(entries[:6]):
            t = e.get("title","?")[:30]
            d = e.get("duration",0) or 0
            ts = f"{int(d)//60}:{int(d)%60:02d}" if d else ""
            kb.append([InlineKeyboardButton(f"{t} {ts}",callback_data=f"a_{i}"),InlineKeyboardButton("Video",callback_data=f"v_{i}")])
        await msg.edit_text("Natijalar (Audio | Video):",reply_markup=InlineKeyboardMarkup(kb))
    except Exception as e:
        await msg.edit_text(f"Xatolik: {e}")

async def btn(u,c):
    q = u.callback_query
    await q.answer()
    uid = q.from_user.id
    entries = cache.get(uid,[])
    if not entries:
        await q.edit_message_text("Qayta qidiring!")
        return
    d = q.data
    idx = int(d.split("_")[1])
    e = entries[idx]
    url = e.get("url") or f"https://youtube.com/watch?v={e.get('id','')}"
    title = e.get("title","?")[:50]
    if d.startswith("a_"):
        await q.edit_message_text(f"Audio yuklanmoqda...")
        try:
            opts = {"format":"bestaudio[ext=m4a]/bestaudio","outtmpl":f"{HOME}/%(id)s.%(ext)s","postprocessors":[{"key":"FFmpegExtractAudio","preferredcodec":"mp3","preferredquality":"128"}],"quiet":True}
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url,download=True)
                fn = f"{HOME}/{info['id']}.mp3"
            if os.path.exists(fn):
                with open(fn,"rb") as f:
                    await c.bot.send_audio(chat_id=q.message.chat_id,audio=f,title=title)
                os.remove(fn)
                await q.edit_message_text("Yuborildi!")
        except Exception as ex:
            await q.edit_message_text(f"Xatolik: {ex}")
    elif d.startswith("v_"):
        await q.edit_message_text(f"Video yuklanmoqda...")
        try:
            opts = {"format":"best[height<=480]/best","outtmpl":f"{HOME}/%(id)s.%(ext)s","quiet":True}
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url,download=True)
                fn = f"{HOME}/{info['id']}.{info['ext']}"
            if os.path.exists(fn):
                with open(fn,"rb") as f:
                    await c.bot.send_video(chat_id=q.message.chat_id,video=f,caption=title)
                os.remove(fn)
                await q.edit_message_text("Video yuborildi!")
        except Exception as ex:
            await q.edit_message_text(f"Xatolik: {ex}")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start",start))
    app.add_handler(MessageHandler(filters.TEXT&~filters.COMMAND,text_handler))
    app.add_handler(CallbackQueryHandler(btn))
    print("Bot ishga tushdi!")
    app.run_polling(drop_pending_updates=True)

if __name__=="__main__":
    main()
