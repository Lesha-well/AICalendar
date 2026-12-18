import os
import asyncio
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram.client.session.aiohttp import AiohttpSession



load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
# Чтобы бот подключался через proxy:
PROXY_URL = os.getenv("PROXY_URL")


if not BOT_TOKEN or not PROXY_URL:
    raise ValueError("BOT_TOKEN не найден")
if not PROXY_URL:
    raise ValueError("PROXY_URL не найден")

router = Router()
dispatcher = Dispatcher()


@router.message(CommandStart())
async def start_message(message: Message):
    text = (
        "Првиет! Это бот, который запишет твои задачи в календарь."
        "Но для начала нужно выбрать часовой пояс."
    )

    await message.answer(text)


# "Пришли задачу, например: \"Поставь встречу на завтра в 2\", а бот отправит тебе событие .ics"

@router.message(F.text)
async def resend(message: Message):
    await message.answer(message.text)


async def main():
    session = AiohttpSession(proxy=PROXY_URL)
    bot = Bot(token=BOT_TOKEN, session=session)
    dispatcher.include_router(router)
    print('тут')
    await dispatcher.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
