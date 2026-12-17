import os
import json
from datetime import datetime
from zoneinfo import ZoneInfo

from openai import OpenAI


# Настройки
MODEL = "openai/gpt-oss-20b"
TIMEZONE = "Europe/Moscow"

# (Цены нужны, чтобы оценивать выходы за бесплатные лимиты)
INPUT_PRICE = 0.17   # USD за 1 млн входных токенов
OUTPUT_PRICE = 0.36  # USD за 1 млн выходных токенов

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise RuntimeError("Не найдена переменная GROQ_API_KEY")

client = OpenAI(
    api_key=api_key,
    base_url="https://api.groq.com/openai/v1",
    timeout=60.0,
    max_retries=1,
)

days_convert = [
    'Понедельник',
    'Вторник',
    'Среда',
    'Четверг',
    'Пятница',
    'Суббота',
    'Воскресенье',
]

# Время фиксируется для контекста всех тестов
reference_now = datetime.now(
    ZoneInfo(TIMEZONE)
)

system_prompt = f"""
Ты — помощник для извлечения календарных событий из сообщений пользователей.

Текущая дата и время пользователя:
{reference_now.isoformat(timespec="minutes")}
Текущий день недели пользователя:
{days_convert[reference_now.weekday()]}
При вычислении относительных дат и времени ориентируйся на текущую дату, день недели и время пользователя.

Часовой пояс: {TIMEZONE}.

Определи, содержит ли сообщение календарное событие.

Возможные статусы:

FULL_EVENT:
Событие распознано, информации достаточно.
Для обычного события нужны дата и время.
Все поля JSON Schema возможно заполнить.
Исключение — явно событие на весь день, например день рождения.

PART_EVENT:
Событие распознано, не всю информацию можно восстановить.
У события точно есть title.
Сообщение точно является событием пользователя.
Событие может иметь дату но не иметь время.

NOT_EVENT:
Сообщение не относится к созданию календарного события.

Правила:
- Относительные даты вычисляй относительно указанного текущего времени и часового пояса.
- Если есть указание названия дня недели, то это указание на ближайший календарный день с таким названием.
- Дату возвращай в формате YYYY-MM-DD.
- Нельзя устанавливать дату меньше текущей.
- Время возвращай в формате HH:MM.
- Не придумывай время начала.
- Не используй время суток вроде "вечером" как точное время.
- Если не удалось установить время события, то установи all_day = false.
- Для событий на весь день установи all_day = true.
- Не превращай обычные вопросы и просьбы в события.
- Если пользователь сообщает о конкретной личной задаче, которую нужно выполнить, но не указывает дату, установи дату на следующий календарный день относительно reference_now. Такие задачи классифицируй как PART_EVENT.
- Если дата известна, но точное время неизвестно, классифицируй событие как PART_EVENT.
- Если пользователь не сообщает о событии или личной задаче, классифицируй событие как NOT_EVENT.

Верни только данные согласно JSON Schema.
"""

json_schema = {
    "type": "object",
    "properties": {
        "status": {
            "type": "string",
            "enum": [
                "FULL_EVENT",
                "PART_EVENT",
                "NOT_EVENT"
            ]
        },
        "title": {
            "type": ["string", "null"]
        },
        "date": {
            "type": ["string", "null"]
        },
        "time": {
            "type": ["string", "null"]
        },
        "all_day": {
            "type": "boolean"
        }
    },
    "required": [
        "status",
        "title",
        "date",
        "time",
        "all_day",
    ],
    "additionalProperties": False
}


test_messages = [
    {
        "name": "Обычное событие",
        "text": "Завтра в 15:00 встреча с преподавателем, "
                "продлится полтора часа."
    },
    {
        "name": "Относительное время",
        "text": "Позвони маме через 2 часа."
    },
    {
        "name": "Обычное событие",
        "text": "На следующей неделе футбол цска спартак играют, "
    },
    {
        "name": "Обычное событие",
        "text": "Ровно через неделю футбол цска спартак играют, нужно сходить поболеть"
    },
    {
        "name": "Событие на весь день",
        "text": "14 января день рождения сестры."
    },
    {
        "name": "Неопределённое время",
        "text": "В пятницу вечером сходить в кино."
    },
    {
        "name": "Нет даты и времени",
        "text": "Нужно записаться к стоматологу."
    },
    {
        "name": "Не календарная задача",
        "text": "Мне нужно рещить уравнения x+3=0"
    },
    {
        "name": "Не календарная задача",
        "text": "Реши уравнение x+3=0"
    },
    {
        "name": "Некорректное время",
        "text": "Завтра в 25:90 встреча."
    }
]


total_input_tokens = 0
total_output_tokens = 0


for index, test in enumerate(test_messages, start=1):

    print("\n" + "=" * 60)
    print(f"ТЕСТ {index}: {test['name']}")
    print(f"Сообщение: {test['text']}")
    print("-" * 60)

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": test["text"]
                }
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "calendar_event",
                    "strict": True,
                    "schema": json_schema
                }
            },
            reasoning_effort="low",
            temperature=0.1
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Модель вернула пустой ответ")

        # Проверяем возможность разбора JSON
        result = json.loads(content)

        print("Ответ модели:")
        print(json.dumps(
            result,
            ensure_ascii=False,
            indent=4
        ))

        usage = response.usage

        if usage:
            input_tokens = usage.prompt_tokens
            output_tokens = usage.completion_tokens

            total_input_tokens += input_tokens
            total_output_tokens += output_tokens

            print(f"\nВходные токены: {input_tokens}")
            print(f"Выходные токены: {output_tokens}")

    except Exception as error:
        print(f"ОШИБКА: {type(error).__name__}: {error}")


# Статистика
estimated_cost = (
    total_input_tokens * INPUT_PRICE
    + total_output_tokens * OUTPUT_PRICE
) / 1_000_000

print("\n" + "=" * 60)
print("ИТОГИ ТЕСТИРОВАНИЯ")
print("=" * 60)

print(f"Модель: {MODEL}")
print(f"Входные токены: {total_input_tokens}")
print(f"Выходные токены: {total_output_tokens}")
print(f"Всего токенов: {total_input_tokens + total_output_tokens}")

print(f"Примерная стоимость: ${estimated_cost:.6f}")
