"""
بوت تيليجرام لتحميل ريلز إنستغرام العامة.

التثبيت:  pip install -U python-telegram-bot yt-dlp
التشغيل:  ضع المتغيرين BOT_TOKEN و CHANNEL (مثل @mychannel) ثم: python reels_bot.py
مهم: أضف البوت مشرفاً في قناتك حتى يستطيع التحقق من الاشتراك.
"""
import asyncio
import logging
import os
import re
import tempfile
from pathlib import Path

import yt_dlp
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import TelegramError
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

TOKEN = os.environ["BOT_TOKEN"]
CHANNEL = os.environ["CHANNEL"]
LINK = re.compile(r"https?://(?:www\.)?instagram\.com/(?:reel|reels|p)/[\w-]+")
MAX_BYTES = 50 * 1024 * 1024  # حد رفع الملفات للبوتات

logging.basicConfig(level=logging.WARNING)

def channel_button():
    url = f"https://t.me/{CHANNEL.lstrip('@')}"
    return InlineKeyboardMarkup([[InlineKeyboardButton("📢 انضم إلى القناة", url=url)]])

async def is_member(context, user_id):
    try:
        member = await context.bot.get_chat_member(CHANNEL, user_id)
    except TelegramError:
        logging.exception("تأكد أن البوت مشرف في القناة")
        return False
    return member.status in ("member", "administrator", "creator")

def download(url, folder):
    options = {
        "outtmpl": f"{folder}/%(id)s.%(ext)s",
        "format": "best[ext=mp4]/best",
        "noplaylist": True,
        "quiet": True,
    }
    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=True)
        return Path(ydl.prepare_filename(info))

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "أهلاً! أرسل رابط ريلز عام وسأحمّله لك.", reply_markup=channel_button()
    )

async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    match = LINK.search(message.text)
    if not match:
        await message.reply_text("أرسل رابط ريلز صحيحاً من إنستغرام.")
        return
    if not await is_member(context, update.effective_user.id):
        await message.reply_text(
            "اشترك في القناة أولاً ثم أعد إرسال الرابط.", reply_markup=channel_button()
        )
        return

    status = await message.reply_text("⏳ جارٍ التحميل...")
    try:
        with tempfile.TemporaryDirectory() as folder:
            path = await asyncio.to_thread(download, match.group(0), folder)
            if path.stat().st_size > MAX_BYTES:
                await status.edit_text("الفيديو أكبر من 50 ميغابايت.")
                return
            with path.open("rb") as video:
                await message.reply_video(
                    video, caption=f"تم التحميل ✅\n{CHANNEL}", reply_markup=channel_button()
                )
        await status.delete()
    except Exception:
        logging.exception("فشل التحميل")
        await status.edit_text("تعذر التحميل. قد يكون الحساب خاصاً أو إنستغرام يقيّد الطلبات.")

def main():
    app = Application.builder().token(TOKEN).concurrent_updates(True).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle))
    app.run_polling()

if __name__ == "__main__":
    main()
