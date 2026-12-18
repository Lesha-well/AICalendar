from ai.ai_model import Model

from tg.tg import bot_main

import asyncio


async def __main__():
    model = Model()
    try:
        await bot_main(model)
    finally:
        await model.close()

if __name__ == "__main__":
    asyncio.run(__main__())
