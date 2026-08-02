"""
MP Manga BOT — core script
Phase 1 features included in this file:
  - /start with the persistent button menu (matches the reference bot's layout)
  - Banner setup flow (upload Banner 1 + Banner 2, per-chat)
  - Automatic banner swap when a PDF is sent (top page + bottom page replaced)
  - Back / Cancel handling on the banner flow

Requires: kurigram, tgcrypto, pymupdf, pillow
Install:  pip install kurigram tgcrypto pymupdf pillow --break-system-packages

Config: set these three as environment variables before running.
  API_ID, API_HASH, BOT_TOKEN
"""

import os
import fitz  # PyMuPDF
from pyrogram import Client, filters
from pyrogram.types import ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton

app = Client(
    "mp_manga_bot",
    api_id=int(os.environ["API_ID"]),
    api_hash=os.environ["API_HASH"],
    bot_token=os.environ["BOT_TOKEN"],
)

BANNER_DIR = "banners"
os.makedirs(BANNER_DIR, exist_ok=True)

user_state = {}


def banner_paths(chat_id: int):
    top = f"{BANNER_DIR}/{chat_id}_top.png"
    bottom = f"{BANNER_DIR}/{chat_id}_bottom.png"
    return top, bottom


def has_banners(chat_id: int) -> bool:
    top, bottom = banner_paths(chat_id)
    return os.path.exists(top) and os.path.exists(bottom)


main_menu = ReplyKeyboardMarkup(
    [
        ["BANNER", "CAPTION"],
        ["CHANNEL STICKERS", "COMPRESS"],
        ["FILE NAME", "FILE TYPE"],
        ["AUTO UPLOAD CHANNELS"],
        ["HYPERLINK", "MERGE SIZE"],
        ["PASSWORD", "REGEX"],
        ["DUMP CHANNEL"],
        ["THUMBNAIL", "UPDATE CHANNEL"],
        ["MANAGE SOURCES"],
    ],
    resize_keyboard=True,
)

back_cancel = InlineKeyboardMarkup(
    [[InlineKeyboardButton("⬅️ Back", callback_data="back"),
      InlineKeyboardButton("❌ Cancel", callback_data="cancel")]]
)


@app.on_message(filters.command("start"))
async def start(client, message):
    user_state.pop(message.chat.id, None)
    await message.reply(
        "MP Manga BOT is online. Choose a setting below:",
        reply_markup=main_menu,
    )


@app.on_message(filters.text & filters.regex("^BANNER$"))
async def banner_start(client, message):
    chat_id = message.chat.id
    user_state[chat_id] = "awaiting_banner_top"
    await message.reply(
        "Send me your **top banner** image (Banner 1).",
        reply_markup=back_cancel,
    )


@app.on_message(filters.photo)
async def banner_receive(client, message):
    chat_id = message.chat.id
    state = user_state.get(chat_id)

    if state == "awaiting_banner_top":
        top, _ = banner_paths(chat_id)
        await message.download(file_name=top)
        user_state[chat_id] = "awaiting_banner_bottom"
        await message.reply(
            "Got it. Now send your **bottom banner** image (Banner 2).",
            reply_markup=back_cancel,
        )
        return

    if state == "awaiting_banner_bottom":
        _, bottom = banner_paths(chat_id)
        await message.download(file_name=bottom)
        user_state.pop(chat_id, None)
        await message.reply(
            "Both banners saved. Every PDF you send from now on will have "
            "its top and bottom pages replaced with these automatically.",
            reply_markup=main_menu,
        )
        return


@app.on_callback_query(filters.regex("^cancel$"))
async def cancel_flow(client, callback_query):
    chat_id = callback_query.message.chat.id
    user_state.pop(chat_id, None)
    await callback_query.message.edit_text("Cancelled.")
    await callback_query.message.reply("Back to the menu:", reply_markup=main_menu)


@app.on_callback_query(filters.regex("^back$"))
async def back_flow(client, callback_query):
    chat_id = callback_query.message.chat.id
    state = user_state.get(chat_id)

    if state == "awaiting_banner_bottom":
        user_state[chat_id] = "awaiting_banner_top"
        await callback_query.message.edit_text(
            "Send me your **top banner** image (Banner 1) again."
        )
        return

    user_state.pop(chat_id, None)
    await callback_query.message.edit_text("Back to the menu.")
    await callback_query.message.reply("Choose a setting:", reply_markup=main_menu)


def replace_banners(input_pdf: str, output_pdf: str, chat_id: int):
    top_banner, bottom_banner = banner_paths(chat_id)

    doc = fitz.open(input_pdf)
    doc.delete_page(0)
    doc.delete_page(len(doc) - 1)

    doc.insert_page(0)
    rect = doc[0].rect
    doc[0].insert_image(rect, filename=top_banner)

    doc.insert_page(len(doc))
    rect = doc[len(doc) - 1].rect
    doc[len(doc) - 1].insert_image(rect, filename=bottom_banner)

    doc.save(output_pdf)
    doc.close()


@app.on_message(filters.document)
async def handle_pdf(client, message):
    if message.document.mime_type != "application/pdf":
        return

    chat_id = message.chat.id

    if not has_banners(chat_id):
        await message.reply(
            "You haven't set your banners yet. Tap BANNER in the menu first."
        )
        return

    await message.reply("Processing your chapter...")

    input_path = f"temp_{chat_id}_in.pdf"
    output_path = f"temp_{chat_id}_out.pdf"
    await message.download(file_name=input_path)

    replace_banners(input_path, output_path, chat_id)

    await message.reply_document(output_path, caption="Banners swapped.")

    os.remove(input_path)
    os.remove(output_path)


if __name__ == "__main__":
    print("Bot is starting...", flush=True)
    app.run()
