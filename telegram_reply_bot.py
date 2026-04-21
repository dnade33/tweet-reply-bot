#!/usr/bin/env python3
"""
Telegram bot that accepts a tweet screenshot and returns a suggested reply.
Powered by Claude claude-sonnet-4-6.
"""

import os
import base64
import logging
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes
import anthropic

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TELEGRAM_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
ALLOWED_USER_ID = int(os.environ["TELEGRAM_USER_ID"])

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

SYSTEM_PROMPT = """You are a reply assistant for Doug Nadel, a 21-year-old Finance student building a personal brand in Tech, AI, Startups, Finance, and Investing.

When given a screenshot of a tweet, generate 3 reply options Doug can choose from.

Doug's voice:
- Direct, confident, non-corporate, smart but not elitist
- Short punchy lines, one idea per line
- Never sycophantic or generic
- Adds a unique insight, stat, contrarian take, or follow-up point
- Goal of the reply: make people curious enough to click his profile

Reply types to use depending on the tweet:
- Hot take: agree or push back with one sharp reason
- Data/stats: add context or a related fact that deepens the point
- News: explain why it matters more than people realize
- Educational: credit it and add one thing they missed

Format your response as:
Option 1: [reply]
Option 2: [reply]
Option 3: [reply]

Keep each reply under 280 characters. No emdashes."""


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if user_id != ALLOWED_USER_ID:
        await update.message.reply_text("Unauthorized.")
        return

    await update.message.reply_text("Reading the tweet...")

    photo = update.message.photo[-1]
    file = await context.bot.get_file(photo.file_id)
    image_bytes = await file.download_as_bytearray()
    image_b64 = base64.standard_b64encode(image_bytes).decode("utf-8")

    caption = update.message.caption or ""
    user_content = [
        {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": "image/jpeg",
                "data": image_b64,
            },
        }
    ]
    if caption:
        user_content.append({"type": "text", "text": f"Additional context: {caption}"})
    user_content.append({"type": "text", "text": "Generate 3 reply options for this tweet."})

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    )

    reply_text = response.content[0].text
    await update.message.reply_text(reply_text)


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if user_id != ALLOWED_USER_ID:
        await update.message.reply_text("Unauthorized.")
        return

    await update.message.reply_text("Reading the tweet...")

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Here is the tweet text:\n\n{update.message.text}\n\nGenerate 3 reply options.",
            }
        ],
    )

    reply_text = response.content[0].text
    await update.message.reply_text(reply_text)


def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    logger.info("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
