"""Логика бота без сети: ответы на сообщения и выбор уведомлений к отправке."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from .azhk import Outage
from .db import DB, MAX_ADDRESSES
from .match import matches, query_stems

ALMATY = timezone(timedelta(hours=5))
EVE_HOUR = 19        # накануне вечером
MORNING_HOUR = 7     # утром в день отключения
MORNING_UNTIL = 12   # позже утреннее уже не шлём

MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля",
          "августа", "сентября", "октября", "ноября", "декабря"]

SOURCE = "Источник: график АО «Алатау Жарық Компаниясы», azhk.kz. Сроки могут переноситься."

HELP = (
    "Я предупреждаю о плановых отключениях света в Алматы.\n\n"
    "Пришлите название вашей улицы или микрорайона, например:\n"
    "• Абая\n• мкр Айгерим-1\n• Карасай батыра\n\n"
    "Я напишу накануне вечером и утром в день отключения.\n\n"
    "/list — мои адреса\n/check — что запланировано по моим адресам\n/clear — удалить все адреса"
)


def human_day(d: date, today: date) -> str:
    s = f"{d.day} {MONTHS[d.month - 1]}"
    if d == today:
        return "сегодня, " + s
    if d == today + timedelta(days=1):
        return "завтра, " + s
    return s


def format_outage(o: Outage, today: date) -> str:
    return f"⚡ {human_day(o.day, today)}, {o.time.replace('-', '–')}\n{o.place}"


def find(db: DB, query: str, today: date) -> list[Outage]:
    return [o for o in db.outages(today) if matches(query, o.place)]


def reply(db: DB, chat_id: int, text: str, today: date) -> str:
    text = (text or "").strip()
    cmd = text.split()[0].lower().split("@")[0] if text else ""
    if cmd in ("/start", "/help"):
        return HELP
    if cmd == "/list":
        addrs = db.addresses(chat_id)
        if not addrs:
            return "Адресов пока нет. Пришлите название улицы."
        return "Ваши адреса:\n" + "\n".join(f"• {a}" for a in addrs)
    if cmd == "/clear":
        db.clear_addresses(chat_id)
        return "Все адреса удалены. Уведомлений больше не будет."
    if cmd == "/check":
        addrs = db.addresses(chat_id)
        if not addrs:
            return "Сначала пришлите название улицы."
        return _report(db, addrs, today)
    if text.startswith("/"):
        return "Не знаю такой команды.\n\n" + HELP
    if len(text) > 80 or not query_stems(text):
        return "Пришлите название улицы или микрорайона, например: Абая или мкр Айгерим-1."
    if not db.add_address(chat_id, text):
        return f"Можно сохранить до {MAX_ADDRESSES} адресов. Удалить все: /clear"
    return f"Сохранил адрес «{text}». Предупрежу накануне вечером и утром в день отключения.\n\n" \
        + _report(db, [text], today)


def _report(db: DB, addrs: list[str], today: date) -> str:
    found: dict[str, Outage] = {}
    for a in addrs:
        for o in find(db, a, today):
            found[o.key] = o
    if not found:
        return "Сейчас по вашим адресам плановых отключений в графике нет."
    items = sorted(found.values(), key=lambda o: (o.day, o.time))
    return "Возможно, отключат свет:\n\n" + "\n\n".join(format_outage(o, today) for o in items) \
        + "\n\n" + SOURCE


def due(db: DB, now: datetime) -> list[tuple[int, str]]:
    """Уведомления, которые пора отправить сейчас: [(chat_id, текст)]. Отмечает их как отправленные."""
    now = now.astimezone(ALMATY)
    today = now.date()
    if now.hour >= EVE_HOUR:
        kind, target, title = "eve", today + timedelta(days=1), "Завтра возможно отключение света"
    elif MORNING_HOUR <= now.hour < MORNING_UNTIL:
        kind, target, title = "morning", today, "Сегодня возможно отключение света"
    else:
        return []
    outages = [o for o in db.outages(target) if o.day == target]
    per_chat: dict[int, dict[str, Outage]] = {}
    for chat_id, query in db.all_addresses():
        for o in outages:
            if matches(query, o.place):
                per_chat.setdefault(chat_id, {})[o.key] = o
    result = []
    for chat_id, items in per_chat.items():
        new = [o for o in items.values() if db.mark_sent(chat_id, o.key, kind)]
        if new:
            body = "\n\n".join(format_outage(o, today) for o in sorted(new, key=lambda o: o.time))
            result.append((chat_id, f"{title}:\n\n{body}\n\n{SOURCE}"))
    return result
