from datetime import date, datetime, time, timedelta, timezone
from uuid import uuid4

from icalendar import Calendar, Event, Todo


def create_ics(event_data: dict, utc_offset: int | str = 3) -> bytes:
    """
    Создаёт .ics по данным события.
    Возвращает содержимое файла в bytes.
    """

    title = event_data.get("title")
    date_value = event_data.get("date")
    time_value = event_data.get("time")
    all_day = event_data.get("all_day", False)

    if not isinstance(title, str) or not title.strip():
        raise ValueError("У события отсутствует название")

    utc_offset = int(utc_offset)

    if not -24 < utc_offset < 24:
        raise ValueError("Некорректное смещение часового пояса")

    calendar = Calendar()
    calendar.add("prodid", "-//ZadachnIIkBot//RU")
    calendar.add("version", "2.0")
    calendar.add("calscale", "GREGORIAN")

    if date_value is None:
        # Если дата неизвестна, создаём задачу VTODO.
        # Она не будет привязана к конкретному дню.
        component = Todo()
        component.add("status", "NEEDS-ACTION")

    else:
        try:
            event_date = date.fromisoformat(date_value)
        except (TypeError, ValueError):
            raise ValueError("Некорректный формат даты")

        component = Event()

        if all_day:
            # Событие на целый день
            component.add("dtstart", event_date)

        elif time_value is not None:
            try:
                event_time = time.fromisoformat(time_value)
            except (TypeError, ValueError):
                raise ValueError("Некорректный формат времени")

            # Сначала интерпретируем время в часовом поясе пользователя.
            local_tz = timezone(timedelta(hours=utc_offset))

            local_datetime = datetime.combine(
                event_date,
                event_time
            ).replace(tzinfo=local_tz)

            utc_datetime = local_datetime.astimezone(timezone.utc)

            component.add("dtstart", utc_datetime)

        else:
            # Дата известна, но точное время неизвестно.
            # В ICS это DATE-only VEVENT.
            component.add("dtstart", event_date)

    component.add("uid", f"{uuid4()}@aicalendar")
    component.add("dtstamp", datetime.now(timezone.utc))
    component.add("summary", title.strip())

    # Добавляем пояснение для неполных событий.
    if date_value is None:
        component.add(
            "description",
            "Дата и время события не указаны."
        )
    elif not all_day and time_value is None:
        component.add(
            "description",
            "Время события не указано."
        )

    calendar.add_component(component)

    return calendar.to_ical()
