import logging
import os
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    filters, ContextTypes
)
import requests
from bs4 import BeautifulSoup

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

BOT_TOKEN = "8515723194:AAF-U7cBFFJZgwjZRGJd13VQ6Q2FYFgh2a4"

attendance_db = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Welcome to the Multi-Purpose Telegram Bot.\nType /help to see what I can do."
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = """
📌 *Available Commands*

/start - Start bot  
/help - Show menu  
/news - Latest headlines  
/ai <question> - Ask AI  
/download <URL> - Download file  
/attendance - Mark attendance  
/list - List attendance  
/convert <amount> <from> <to> - Convert currency
"""
    await update.message.reply_markdown(help_text)

async def news(update: Update, context: ContextTypes.DEFAULT_TYPE):
    URL = "https://www.bbc.com/news"
    page = requests.get(URL)
    soup = BeautifulSoup(page.content, "html.parser")
    headlines = soup.find_all("h2")[:5]
    news_list = "\n\n• ".join([h.text.strip() for h in headlines])
    await update.message.reply_text("📰 *Top News Headlines:*\n\n• " + news_list)

async def ai(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) == 0:
        return await update.message.reply_text("Usage: /ai <your question>")
    question = " ".join(context.args)
    answer = f"🤖 *AI Response*\n\nYou asked: {question}"
    await update.message.reply_markdown(answer)

async def download(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) == 0:
        return await update.message.reply_text("Usage: /download <URL>")
    url = context.args[0]
    try:
        filename = url.split("/")[-1]
        r = requests.get(url)
        with open(filename, "wb") as f:
            f.write(r.content)
        await update.message.reply_document(open(filename, "rb"))
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")

async def attendance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user.full_name
    attendance_db[user] = "Present"
    await update.message.reply_text(f"✔ Attendance marked for {user}")

async def list_attendance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not attendance_db:
        return await update.message.reply_text("No attendance records yet.")
    report = "\n".join([f"{name}: {status}" for name, status in attendance_db.items()])
    await update.message.reply_text("📋 *Attendance List:*\n\n" + report)

async def convert(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) != 3:
        return await update.message.reply_text("Usage: /convert 100 USD NGN")
    amount, from_currency, to_currency = context.args
    url = f"https://api.exchangerate-api.com/v4/latest/{from_currency.upper()}"
    data = requests.get(url).json()
    try:
        rate = data["rates"][to_currency.upper()]
        converted = float(amount) * rate
        await update.message.reply_text(
            f"{amount} {from_currency.upper()} = {converted:.2f} {to_currency.upper()}"
        )
    except:
        await update.message.reply_text("❌ Invalid currency symbols.")

async def auto_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.lower()
    replies = {
        "hello": "Hi! 👋",
        "hi": "Hello there!",
        "good morning": "Good morning ☀️",
        "good evening": "Good evening 🌙",
    }
    for key, reply in replies.items():
        if key in text:
            return await update.message.reply_text(reply)
    await update.message.reply_text("I didn't understand that. Type /help.")

def main():
    if not BOT_TOKEN:
        raise ValueError("❌ BOT_TOKEN is missing! Add it in Render Environment Variables.")
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("news", news))
    app.add_handler(CommandHandler("ai", ai))
    app.add_handler(CommandHandler("download", download))
    app.add_handler(CommandHandler("attendance", attendance))
    app.add_handler(CommandHandler("list", list_attendance))
    app.add_handler(CommandHandler("convert", convert))
    app.add_handler(MessageHandler(filters.TEXT, auto_reply))
    print("🚀 Bot is running on Render...")
    app.run_polling()

if __name__ == "__main__":
    main()
