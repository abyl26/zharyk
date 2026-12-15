"""Запуск бота «Жарық»: py bot.py

Токен бота берётся из переменной окружения ZHARYK_TOKEN или из файла .env рядом
(строка ZHARYK_TOKEN=...). Файл .env не попадает в git.
"""
from __future__ import annotations

import logging
import os
import time
from datetime import datetime
from pathlib import Path

from zharyk import azhk
from zharyk.db import DB
from zharyk.notify import ALMATY, due, reply
from zharyk.tg import Telegram

ROOT = Path(__file__).parent
REFRESH_EVERY = 3 * 60 * 60  # график обновляем раз в 3 часа

log = logging.getLogger("zharyk")


def load_token() -> str:
    token = os.environ.get("ZHARYK_TOKEN", "")
    env = ROOT / ".env"
    if not token and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("ZHARYK_TOKEN="):
                token = line.split("=", 1)[1].strip()
    if not token:
        raise SystemExit("Нет токена: создайте файл .env со строкой ZHARYK_TOKEN=<токен от @BotFather>")
    return token


def refresh(db: DB) -> None:
    today = datetime.now(ALMATY).date()
    outages = azhk.load_upcoming(today)
    if outages:  # пустой ответ сайта не должен стирать график
        db.replace_outages(outages)
    db.set("refreshed", str(time.time()))
    log.info("график обновлён: %d отключений", len(outages))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    tg = Telegram(load_token())
    db = DB(str(ROOT / "zharyk.db"))
    offset = None
    last_refresh = 0.0
    while True:
        try:
            if time.time() - last_refresh > REFRESH_EVERY:
                last_refresh = time.time()
                refresh(db)
            for chat_id, text in due(db, datetime.now(ALMATY)):
                try:
                    tg.send(chat_id, text)
                except Exception as e:  # например, человек заблокировал бота
                    log.warning("не отправлено в %s: %s", chat_id, e)
            for upd in tg.updates(offset):
                offset = upd["update_id"] + 1
                msg = upd.get("message") or {}
                if "chat" in msg:
                    today = datetime.now(ALMATY).date()
                    tg.send(msg["chat"]["id"], reply(db, msg["chat"]["id"], msg.get("text", ""), today))
        except KeyboardInterrupt:
            break
        except Exception:
            log.exception("ошибка, повтор через 30 секунд")
            time.sleep(30)


if __name__ == "__main__":
    main()
