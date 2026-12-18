from dataclasses import dataclass

from data.users import USERS_DATA
from ai.ai_model import Model
from calendar_files.ics import create_ics

@dataclass
class EventResult:
    ics_data: bytes | None = None
    filename: str | None = None
    message: str | None = None


async def create_event(user_id: str, text: str, model: Model) -> EventResult:
    if check_limit(user_id) <= 0:
        return EventResult(message="Потрачен лимит сообщений.")

    try:
        utc_offset = USERS_DATA.get_user_timezone(user_id)
        event = await model.ask(text, utc_offset)
        USERS_DATA.decrement_user_limit(user_id)

        event_type = classify_event(event)

        if event_type == "NOT_EVENT":
            return EventResult(
            message="Не удалось распознать календарное событие из вашего сообщения."
        )

        if event_type == "FULL_EVENT":
            ics_data = create_full_event(event, utc_offset)
        else:
            ics_data = create_part_event(event, utc_offset)

        return EventResult(
            ics_data=ics_data,
            filename="calendar_event.ics"
        )

    except Exception as err:
        raise err


def check_limit(user_id: str):
    user_limit = USERS_DATA.get_user_limit(user_id)
    return user_limit


def create_user(user_id: str, utc_offset: int = 0):
    USERS_DATA.add_user_with_timezone(str(user_id), utc_offset)


def classify_event(event: dict):
    if not isinstance(event, dict):
        raise ValueError("Не удалось распознать ответ модели. Ответ должен быть словарём")

    status = event.get("status")

    if status == "NOT_EVENT":
        return "NOT_EVENT"

    if status not in ("FULL_EVENT", "PART_EVENT"):
        raise ValueError("Неизвестный статус события")

    title = event.get("title")

    if not isinstance(title, str) or not title.strip():
        raise ValueError("У события отсутствует название")

    return status


def create_full_event(event: dict, utc_offset: int) -> bytes:
    return create_ics(event, utc_offset)


def create_part_event(event: dict, utc_offset: int):
    return create_ics(event, utc_offset)
