"""Собирает site/data.json из графика АЖК: py build_site.py

В data.json только открытый график, никаких данных пользователей. Для каждого
отключения заранее посчитаны «основы» слов (stems), а сайт сверяет с ними запрос
так же, как бот (zharyk/match.py).
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

from zharyk import azhk
from zharyk.match import _stem, words
from zharyk.notify import ALMATY

OUT = Path(__file__).parent / "site" / "data.json"


def build(outages: list[azhk.Outage], now: datetime) -> dict:
    return {
        "updated": now.isoformat(timespec="minutes"),
        "source": azhk.LIST_URL,
        "outages": [
            {
                "day": o.day.isoformat(),
                "time": o.time,
                "unit": o.unit,
                "place": o.place,
                "stems": sorted({_stem(w) for w in words(o.place)}),
            }
            for o in sorted(outages, key=lambda o: (o.day, o.time))
        ],
    }


def main() -> None:
    now = datetime.now(ALMATY)
    outages = azhk.load_upcoming(now.date())
    if not outages and OUT.exists():
        sys.exit("График пустой — оставляю прежний data.json")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(build(outages, now), ensure_ascii=False, separators=(",", ":")),
                   encoding="utf-8")
    print(f"site/data.json: {len(outages)} отключений")


if __name__ == "__main__":
    main()
