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

from zharyk import azhk, streets
from zharyk.match import _stem, words
from zharyk.notify import ALMATY, MONTHS

SITE = Path(__file__).parent / "site"
OUT = SITE / "data.json"
# Все улицы, которые хоть раз были в графике: страница улицы остаётся, даже когда отключений нет.
REGISTRY = Path(__file__).parent / "data" / "streets.json"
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
    # robots.txt не делаем: Google читает его только в корне домена (abyl26.github.io),
    # поэтому sitemap передаётся вручную в Google Search Console.


# ---------- страницы улиц ----------

def update_registry(reg: dict, outages: list[azhk.Outage]) -> dict:
    """Добавляет в реестр улицы из графика: как пишется название, род места, первый и последний день."""
    for o in outages:
        day = o.day.isoformat()
        for kind, name in streets.extract(o.place):
            k = streets.key(name)
            if not k:
                continue
            e = reg.setdefault(k, {"forms": {}, "kinds": {}, "first": day, "last": day})
            # без счётчиков: повторная сборка с тем же графиком не меняет файл
            e["forms"][name] = 1
            e["kinds"][kind] = 1
            e["first"], e["last"] = min(e["first"], day), max(e["last"], day)
    used = {e["slug"] for e in reg.values() if "slug" in e}
    for k in sorted(reg):
        e = reg[k]
        e["name"] = max(e["forms"], key=lambda f: (len(f), f))  # полное написание: «Кабанбай батыра»
        e["kind"] = min(e["kinds"], key=["avenue", "district", "village", "street"].index)
        if "slug" not in e:  # адрес страницы не меняется, даже если название потом пишут иначе
            base = slug = streets.slug(e["name"])
            n = 2
            while slug in used:
                slug, n = f"{base}-{n}", n + 1
            e["slug"] = slug
            used.add(slug)
    return reg


def _place_stems(place: str) -> set[str]:
    return {_stem(w) for w in words(place)}


def _highlight(place: str, stems: set[str]) -> str:
    out, pos = [], 0
    for m in re.finditer(r"[А-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІіA-Za-z]+", place):
        out.append(escape(place[pos:m.start()]))
        w = m.group(0)
        hit = any(_stem(x) in stems for x in words(w))
        out.append(f"<mark>{escape(w)}</mark>" if hit else escape(w))
        pos = m.end()
    out.append(escape(place[pos:]))
    return "".join(out)


def _ver(name: str) -> str:
    import hashlib
    return hashlib.sha1((SITE / name).read_bytes()).hexdigest()[:8]


def _date_ru(d) -> str:
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def _shell(title: str, desc: str, url: str, body: str, depth: int) -> str:
    up = "../" * depth
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{URL}icon-512.png">
<meta property="og:locale" content="ru_KZ">
<meta name="theme-color" content="#F4F6F1">
<link rel="icon" href="{up}icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{up}icon-192.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Onest:wght@400;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}style.css?v={_ver("style.css")}">
</head>
<body>
<main>
  <header class="top">
    <a class="logo" href="{up}" aria-label="Жарық">
      <svg viewBox="0 0 26 26" aria-hidden="true"><rect x="0" y="0" width="12" height="12" rx="2"/><rect x="14" y="0" width="12" height="12" rx="2"/><rect x="0" y="14" width="12" height="12" rx="2"/><rect x="14" y="14" width="12" height="12" rx="2" class="off"/></svg>
      <span>жарық</span>
    </a>
    <div class="right"><span class="by">by Abylai</span></div>
  </header>
{body}
  <footer>
    <p>Данные: <a href="{azhk.LIST_URL}" rel="noopener">график АО «Алатау Жарық Компаниясы»</a>. Обновляется каждые 3 часа.</p>
    <p>Работы могут перенести или провести без отключения. Номер дома не проверяем: посмотрите полный текст строки графика.</p>
    <p>Аварии и вопросы: контакт-центр АЖК <a href="tel:+77273569999">356-99-99</a>.</p>
    <p class="made">Жарық делает <a href="https://github.com/abyl26" rel="noopener" target="_blank">Абылай</a></p>
    <p class="family">Ещё проект: <a href="https://abyl26.github.io/tarif/">Арзан — самый дешёвый тариф связи и домашний интернет</a></p>
  </footer>
</main>
</body>
</html>
"""


def street_page(e: dict, items: list[azhk.Outage], now: datetime) -> str:
    kind_word, where = streets.KINDS[e["kind"]]
    name = e["name"]
    stems = streets.stems_of(e["key"])
    title = f"Отключение света {where} {name} (Алматы) — график | Жарық"
    if items:
        days = sorted({o.day for o in items})
        when = ", ".join(f"{d.day} {MONTHS[d.month - 1]}" for d in days)
        desc = f"Плановые отключения света {where} {name} в Алматы: {when}. Время и адреса по графику АЖК."
        rows = "".join(
            f'<div class="item"><span class="time">{WEEKDAYS[o.day.weekday()]}, {o.day.day} {MONTHS[o.day.month - 1]}, '
            f'{escape(o.time.replace("-", "–"))}</span> <span class="unit">{escape(o.unit)}</span>'
            f"<p>{_highlight(o.place, stems)}</p></div>"
            for o in sorted(items, key=lambda o: (o.day, o.time)))
        answer = (f'<article class="answer off"><p class="verdict">{kind_word.capitalize()} {escape(name)} есть в графике: '
                  f"{len(items)} {_plural(len(items))}</p>{rows}"
                  f'<p class="meta">Обновлено {now.day} {MONTHS[now.month - 1]} в {now:%H:%M}.</p></article>')
    else:
        desc = (f"Когда отключат свет {where} {name} в Алматы. Сейчас плановых отключений нет; "
                f"страница обновляется каждые 3 часа по графику АЖК.")
        last = datetime.fromisoformat(e["last"]).date()
        answer = (f'<article class="answer ok"><p class="verdict">Сейчас плановых отключений {where} '
                  f"{escape(name)} нет</p><p>В опубликованном графике АЖК на эту и следующую неделю этого места нет. "
                  f"Последний раз оно было в графике {_date_ru(last)}.</p>"
                  f'<p class="meta">Проверено {now.day} {MONTHS[now.month - 1]} в {now:%H:%M}.</p></article>')
    body = f"""  <p class="crumbs"><a href="../../">Жарық</a> › <a href="../../streets/">Улицы</a> › {escape(name)}</p>
  <section class="hero">
    <h1>Отключение света {where} {escape(name)}</h1>
    <p class="lead">Плановые отключения света в Алматы по графику АО «Алатау Жарық Компаниясы»: дни, время и адреса.</p>
    <p class="kk" lang="kk">{escape(name)}: Алматыда жарық өшіру кестесі.</p>
  </section>
  {answer}
  <div class="actions"><a class="btn" href="../../">Проверить другую улицу</a><a class="btn ghost" href="../../streets/">Все улицы</a></div>
"""
    return _shell(title, desc, f"{URL}street/{e['slug']}/", body, 2)


def _plural(n: int) -> str:
    if n % 10 == 1 and n % 100 != 11:
        return "отключение"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return "отключения"
    return "отключений"


def streets_index(entries: list[dict], counts: dict[str, int]) -> str:
    groups: dict[str, list[dict]] = {}
    for e in sorted(entries, key=lambda e: e["name"].lower()):
        groups.setdefault(e["name"][0].upper(), []).append(e)
    parts = []
    for letter, es in groups.items():
        lis = "".join(
            f'<li><a href="../street/{e["slug"]}/">{escape(e["name"])}</a>'
            + (f'<span class="now">{counts[e["key"]]}</span>' if counts.get(e["key"]) else "") + "</li>"
            for e in es)
        parts.append(f'<section class="letter"><h3>{escape(letter)}</h3><ul>{lis}</ul></section>')
    body = f"""  <p class="crumbs"><a href="../">Жарық</a> › Улицы</p>
  <section class="hero">
    <h1>Улицы и микрорайоны Алматы в графике отключений света</h1>
    <p class="lead">Все места, которые были в графике плановых отключений АЖК. Число рядом с названием — отключения на эту и следующую неделю.</p>
  </section>
  <div class="letters">{"".join(parts)}</div>
"""
    return _shell("Улицы Алматы: график отключений света по улицам | Жарық",
                  "Список улиц и микрорайонов Алматы с плановыми отключениями света. Откройте свою улицу и узнайте, когда отключат свет.",
                  f"{URL}streets/", body, 1)


def write_street_pages(reg: dict, outages: list[azhk.Outage], now: datetime) -> int:
    import shutil
    for d in ("street", "streets"):
        shutil.rmtree(SITE / d, ignore_errors=True)
    stems_by_outage = [(o, _place_stems(o.place)) for o in outages]
    entries, counts = [], {}
    for k, e in reg.items():
        e = {**e, "key": k}
        need = streets.stems_of(k)
        items = [o for o, st in stems_by_outage if need <= st]
        counts[k] = len(items)
        page = SITE / "street" / e["slug"] / "index.html"
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(street_page(e, items, now), encoding="utf-8")
        entries.append(e)
    (SITE / "streets").mkdir(exist_ok=True)
    (SITE / "streets" / "index.html").write_text(streets_index(entries, counts), encoding="utf-8")
    today = now.date().isoformat()
    urls = [(URL, today), (URL + "streets/", today)] + [
        (f"{URL}street/{e['slug']}/", today if counts[e["key"]] else e["last"]) for e in entries]
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{u}</loc><lastmod>{m}</lastmod></url>" for u, m in urls)
        + "</urlset>\n", encoding="utf-8")
    return len(entries)


def load_registry() -> dict:
    return json.loads(REGISTRY.read_text(encoding="utf-8")) if REGISTRY.exists() else {}


def save_registry(reg: dict) -> None:
    REGISTRY.parent.mkdir(exist_ok=True)
    REGISTRY.write_text(json.dumps(reg, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def outages_from_data() -> list[azhk.Outage]:
    """Прежний график из data.json — если сайт АЖК не ответил, страницы всё равно собираются."""
    from datetime import date
    d = json.loads(OUT.read_text(encoding="utf-8"))
    return [azhk.Outage(day=date.fromisoformat(o["day"]), time=o["time"], unit=o["unit"], object="", place=o["place"])
            for o in d["outages"]]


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
    try:
        outages = azhk.load_upcoming(now.date())
    except Exception as err:  # сайт АЖК не ответил
        print(f"График не скачан ({err}) — собираю страницы из прежнего data.json")
        outages = []
    fresh = bool(outages)
    if not fresh:
        outages = [o for o in outages_from_data() if o.day >= now.date()] if OUT.exists() else []
    reg = load_registry()
    if fresh:
        OUT.parent.mkdir(exist_ok=True)
        OUT.write_text(json.dumps(build(outages, now), ensure_ascii=False, separators=(",", ":")),
                       encoding="utf-8")
        write_pages(outages, now)
        reg = update_registry(reg, outages)
        save_registry(reg)
    n = write_street_pages(reg, outages, now)
    print(f"site/data.json и index.html: {len(outages)} отключений; страниц улиц: {n}")
    if not fresh:
        sys.exit(1)


if __name__ == "__main__":
    main()
