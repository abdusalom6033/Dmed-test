"""Vercel serverless webhook: Telegram bu manzilga yangilanishlarni yuboradi."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aiogram import Bot
from aiogram.types import Update
from fastapi import FastAPI, HTTPException, Request

from bot import dp

app = FastAPI()
SECRET = os.getenv("WEBHOOK_SECRET", "")


@app.get("/{path:path}")
async def health(path: str = ""):
    return {"ok": True}


@app.post("/{path:path}")
async def webhook(request: Request, path: str = ""):
    if SECRET and request.headers.get("x-telegram-bot-api-secret-token") != SECRET:
        raise HTTPException(status_code=403)
    bot = Bot(os.environ["BOT_TOKEN"])
    try:
        update = Update.model_validate(await request.json(), context={"bot": bot})
        await dp.feed_update(bot, update)
    finally:
        await bot.session.close()
    return {"ok": True}
