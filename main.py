from ai.ai_model import Model
import asyncio


async def main():

    m = Model()

    res = await m.ask('Мне надо послезавтра ровно в 15:00 составить подробное расписание на следующую среду')
    print(m.get_spent_tokens())
    print(res)

asyncio.run(main())
