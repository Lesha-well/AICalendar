import os
import asyncio
from dotenv import load_dotenv
import json

from aiogram import Bot, Dispatcher, Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram.client.session.aiohttp import AiohttpSession

from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import CallbackQuery

from data.users import USERS_DATA
from ai.ai_model import Model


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
        "Првиет!\n"
        "Это бот, который запишет твои задачи в календарь.\n"
        "Но для начала нужно выбрать часовой пояс."
    )

    keyboard = create_keyboard()

    await message.answer(text, reply_markup=keyboard.as_markup())


def create_keyboard():
    builder = InlineKeyboardBuilder()

    for offset in range(-1, 10):
        sign = "+" if offset > 0 else "-"
        builder.button(
            text=f"МСК{sign}{abs(offset)}",
            callback_data=f"tz:{offset}"
        )

    builder.adjust(1)

    return builder


@router.callback_query(F.data.startswith("tz:"))
async def timezone_selected(callback: CallbackQuery):
    offset = int(callback.data.split(":")[1])
    utc_offset = 3 + offset

    await callback.message.edit_reply_markup(reply_markup=None)

    try:
        USERS_DATA.add_user_with_timezone(str(callback.from_user.id), utc_offset)
        await callback.message.answer(f"Выбран часовой пояс МСК{offset:+}.")
    except Exception as err:
        await callback.message.answer(f"Не удалось выбрать часовой пояс. Будет использован МСК")
        print(f"ОШИБКА записи часового пояса. {type(err).__name__}, {err}")

    await callback.message.answer(f"Теперь пришли задачу.\n"
                                  f"Например: \"Позвонить маме завтра в 18\"\n"
                                  f"Бот отправит тебе событие .ics")


@router.message(F.text)
async def event_create(message: Message, model: Model):
    user_id = str(message.from_user.id)
    user_limit = USERS_DATA.get_user_limit(user_id)
    if user_limit > 0:

        try:
            event = await model.ask(message.text, USERS_DATA.get_user_timezone(user_id))
            await message.answer(json.dumps(event))
            USERS_DATA.decrement_user_limit(user_id)
        except Exception as err:
            await message.answer("Ошибка в формировании события" + f"{type(err).__name__}{err}")

    else:
        await message.answer(message.text + "\nПотрачен лимит сообщений.")


async def bot_main(model: Model):
    session = AiohttpSession(proxy=PROXY_URL)
    bot = Bot(token=BOT_TOKEN, session=session)
    dispatcher.include_router(router)
    print('Бот запустился')
    await dispatcher.start_polling(bot, model=model)


if __name__ == '__main__':
    asyncio.run(bot_main())
