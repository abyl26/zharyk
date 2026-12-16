"""Собирает site/data.json из графика АЖК: py build_site.py

В data.json только открытый график, никаких данных пользователей. Для каждого
отключения заранее посчитаны «основы» слов (stems), а сайт сверяет с ними запрос
так же, как бот (zharyk/match.py).
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from html import escape
from pathlib import Path

from zharyk import azhk
from zharyk.match import _stem, words
from zharyk.notify import ALMATY, MONTHS

SITE = Path(__file__).parent / "site"
OUT = SITE / "data.json"
URL = "https://abyl26.github.io/zharyk/"
WEEKDAYS = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]


def render_days(outages: list[azhk.Outage]) -> str:
    """График обычным HTML внутри страницы — чтобы поисковики видели названия улиц без скрипта."""
    by_day: dict = {}
    for o in sorted(outages, key=lambda o: (o.day, o.time)):
        by_day.setdefault(o.day, []).append(o)
    parts = []
    for day, items in by_day.items():
        title = f"{WEEKDAYS[day.weekday()]}, {day.day} {MONTHS[day.month - 1]}"
        rows = "".join(
            f'<div class="item"><span class="time">{escape(o.time.replace("-", "–"))}</span> '
            f'<span class="unit">{escape(o.unit)}</span><p>{escape(o.place)}</p></div>'
            for o in items)
        parts.append(f'<details><summary>{title}<span class="count">{len(items)}</span></summary>{rows}</details>')
    return "".join(parts) or '<p class="empty">В опубликованном графике нет плановых отключений.</p>'


def fill(html: str, name: str, content: str) -> str:
    return re.sub(rf"<!--{name}-->.*?<!--/{name}-->", lambda _: f"<!--{name}-->{content}<!--/{name}-->",
                  html, count=1, flags=re.S)


def bust(html: str) -> str:
    """Метка версии у app.js и style.css: после обновления браузер не возьмёт старый файл из кэша."""
    import hashlib

    def ver(m):
        name = m.group(2)
        return f'{m.group(1)}="{name}?v={hashlib.sha1((SITE / name).read_bytes()).hexdigest()[:8]}"'
    return re.sub(r'(src|href)="(app\.js|style\.css)(?:\?v=\w+)?"', ver, html)


def write_pages(outages: list[azhk.Outage], now: datetime) -> None:
    page = SITE / "index.html"
    html = bust(page.read_text(encoding="utf-8"))
    html = fill(html, "DAYS", render_days(outages))
    html = fill(html, "UPDATED", f"{now.day} {MONTHS[now.month - 1]} в {now:%H:%M}")
    page.write_text(html, encoding="utf-8")
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"<url><loc>{URL}</loc><lastmod>{now.date().isoformat()}</lastmod><changefreq>daily</changefreq></url>"
        "</urlset>\n", encoding="utf-8")
    # robots.txt не делаем: Google читает его только в корне домена (abyl26.github.io),
    # поэтому sitemap передаётся вручную в Google Search Console.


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
    write_pages(outages, now)
    print(f"site/data.json и index.html: {len(outages)} отключений")


if __name__ == "__main__":
    main()
