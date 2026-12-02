import os
import io
import logging
import asyncio
from typing import Optional

import requests
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
REMOVE_BG_API_KEY = os.getenv("REMOVE_BG_API_KEY")

# remove.bg accepts images up to its current API limits.
# Keep a conservative Telegram download limit to avoid memory/time problems.
MAX_DOWNLOAD_BYTES = 10 * 1024 * 1024
REQUEST_TIMEOUT = (15, 120)

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("BackgroundRemoverPro")


def remove_background(image_bytes: bytes, filename: str) -> bytes:
    """Send an image to remove.bg and return transparent PNG bytes."""
    response = requests.post(
        "https://api.remove.bg/v1.0/removebg",
        headers={"X-Api-Key": REMOVE_BG_API_KEY},
        files={"image_file": (filename, image_bytes)},
        data={"size": "auto", "format": "png"},
        timeout=REQUEST_TIMEOUT,
    )

    if response.status_code != 200:
        try:
            payload = response.json()
            errors = payload.get("errors", [])
            message = "; ".join(
                item.get("title", "Unknown remove.bg error")
                for item in errors
            ) or str(payload)
        except ValueError:
            message = response.text[:500] or "Unknown API error"

        raise RuntimeError(
            f"remove.bg returned HTTP {response.status_code}: {message}"
        )

    content_type = response.headers.get("Content-Type", "")
    if "image" not in content_type.lower():
        raise RuntimeError("The background-removal service did not return an image.")

    return response.content


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "👋 স্বাগতম Background Remover Pro-তে!\n\n"
        "📸 আপনার ছবি পাঠান। আমি স্বয়ংক্রিয়ভাবে ব্যাকগ্রাউন্ড "
        "রিমুভ করে Transparent PNG পাঠাব।\n\n"
        "সমর্থিত ফরম্যাট: JPG, JPEG, PNG\n"
        "সাহায্য: /help"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "ব্যবহার করার নিয়ম:\n"
        "১) একটি ছবি পাঠান।\n"
        "২) ব্যাকগ্রাউন্ড রিমুভ হওয়া পর্যন্ত অপেক্ষা করুন।\n"
        "৩) পাওয়া PNG ফাইল ডাউনলোড করুন।\n\n"
        "ছবি হিসেবে পাঠান অথবা JPG/PNG ফাইল Document হিসেবে পাঠান।"
    )


async def process_image(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    file_id: str,
    filename: str,
) -> None:
    message = update.effective_message
    if message is None:
        return

    status = await message.reply_text(
        "⏳ ছবি পেয়েছি। ব্যাকগ্রাউন্ড রিমুভ করা হচ্ছে...\n"
        "কিছুক্ষণ অপেক্ষা করুন।"
    )

    try:
        await context.bot.send_chat_action(
            chat_id=message.chat_id,
            action=ChatAction.UPLOAD_DOCUMENT,
        )

        telegram_file = await context.bot.get_file(file_id)
        image_stream = io.BytesIO()
        await telegram_file.download_to_memory(out=image_stream)
        image_bytes = image_stream.getvalue()

        if not image_bytes:
            raise RuntimeError("ছবিটি খালি বা ডাউনলোড করা যায়নি।")
        if len(image_bytes) > MAX_DOWNLOAD_BYTES:
            raise RuntimeError("ছবিটি ১০ MB-এর বেশি। ছোট ছবি পাঠান।")

        result_bytes = await asyncio.to_thread(
            remove_background, image_bytes, filename
        )

        output = io.BytesIO(result_bytes)
        output.name = "background_removed.png"
        output.seek(0)

        await message.reply_document(
            document=output,
            filename="background_removed.png",
            caption=(
                "✅ Background Removed Successfully!\n\n"
                "আপনার Transparent PNG তৈরি হয়েছে। "
                "ছবিটি ডাউনলোড করতে ফাইলের ওপর চাপ দিন।"
            ),
        )
        await status.delete()

    except requests.Timeout:
        logger.warning("remove.bg request timed out")
        await status.edit_text(
            "⌛ প্রসেস করতে বেশি সময় লাগছে। অনুগ্রহ করে আবার চেষ্টা করুন।"
        )
    except Exception as exc:
        logger.exception("Image processing failed: %s", exc)
        safe_message = str(exc)
        if "402" in safe_message or "credits" in safe_message.lower():
            user_error = "❌ remove.bg API credit শেষ বা পেমেন্ট প্রয়োজন। API account পরীক্ষা করুন।"
        elif "401" in safe_message or "403" in safe_message:
            user_error = "❌ remove.bg API Key সঠিক নয় বা অনুমতি নেই।"
        elif "413" in safe_message:
            user_error = "❌ ছবিটি API-এর অনুমোদিত সাইজের চেয়ে বড়।"
        else:
            user_error = (
                "❌ ছবিটি প্রসেস করা যায়নি। পরে আবার চেষ্টা করুন।\n"
                "সমস্যা চলতে থাকলে বট অ্যাডমিনের সঙ্গে যোগাযোগ করুন।"
            )
        await status.edit_text(user_error)


async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    photo = update.message.photo[-1]
    await process_image(
        update,
        context,
        file_id=photo.file_id,
        filename="photo.jpg",
    )


async def document_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    document = update.message.document
    mime = (document.mime_type or "").lower()
    name = document.file_name or "image"

    if mime not in ("image/jpeg", "image/png", "image/webp") and not name.lower().endswith(
        (".jpg", ".jpeg", ".png", ".webp")
    ):
        await update.message.reply_text(
            "❌ অনুগ্রহ করে JPG, JPEG, PNG অথবা WEBP ছবি পাঠান।"
        )
        return

    await process_image(
        update,
        context,
        file_id=document.file_id,
        filename=name,
    )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("Unhandled Telegram error", exc_info=context.error)


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is missing.")
    if not REMOVE_BG_API_KEY:
        raise RuntimeError("REMOVE_BG_API_KEY environment variable is missing.")

    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(MessageHandler(filters.PHOTO, photo_handler))
    application.add_handler(
        MessageHandler(filters.Document.ALL, document_handler)
    )
    application.add_error_handler(error_handler)

    logger.info("Background Remover Pro bot is starting...")
    application.run_polling(
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=False,
    )


if __name__ == "__main__":
    main()
