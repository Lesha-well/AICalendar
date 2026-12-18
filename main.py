from ai.ai_model import Model

from tg.tg import bot_main

import asyncio


async def __main__():
    await bot_main(model=Model())


if __name__ == "__main__":
    asyncio.run(__main__())

