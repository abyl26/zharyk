"""Загрузка и разбор графика плановых отключений АО «Алатау Жарық Компаниясы» (Алматы)."""
from __future__ import annotations

import hashlib
import re
import urllib.request
from dataclasses import dataclass
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urljoin

BASE = "https://www.azhk.kz"
LIST_URL = BASE + "/ru/spetsialnye-razdely/all-graphics"
USER_AGENT = "Mozilla/5.0 (compatible; ZharykBot/0.1)"

DATE_RE = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")
TIME_RE = re.compile(r"\d{1,2}[.:]\d{2}")
WEEK_TITLE_RE = re.compile(r"город\s+Алматы\s+с\s+(\d{1,2}\.\d{1,2}\.\d{4})", re.I)


@dataclass(frozen=True)
class Outage:
    day: date
    time: str      # «09.00-17.00», как в графике
    unit: str      # РЭС-1, РЭС-2 ...
    object: str    # диспетчерское наименование (ТП, ВЛ)
    place: str     # улицы и адреса — по ним ищем

    @property
    def key(self) -> str:
        raw = f"{self.day.isoformat()}|{self.time}|{self.object}|{self.place}"
        return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def fetch(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


class _Collector(HTMLParser):
    """Собирает ссылки (текст, href) и ячейки таблиц (таблица → строки → ячейки)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.tables: list[list[list[str]]] = []
        self._href: str | None = None
        self._link_text: list[str] = []
        self._cell: list[str] | None = None
        self._span = (1, 1)
        self._depth = 0

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._link_text = []
        elif tag == "table":
            self._depth += 1
            if self._depth == 1:
                self.tables.append([])
        elif tag == "tr" and self._depth:
            self.tables[-1].append([])
        elif tag in ("td", "th") and self._depth and self.tables[-1]:
            a = dict(attrs)
            self._span = (_int(a.get("rowspan")), _int(a.get("colspan")))
            self._cell = []
        elif tag == "br" and self._cell is not None:
            self._cell.append(" ")

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append((_clean("".join(self._link_text)), self._href))
            self._href = None
        elif tag == "table" and self._depth:
            self._depth -= 1
        elif tag in ("td", "th") and self._cell is not None:
            self.tables[-1][-1].append((_clean("".join(self._cell)), *self._span))
            self._cell = None

    def handle_data(self, data):
        if self._href is not None:
            self._link_text.append(data)
        if self._cell is not None:
            self._cell.append(data)


def _int(value: str | None) -> int:
    try:
        return max(1, int(value or 1))
    except ValueError:
        return 1


def _grid(rows: list[list[tuple[str, int, int]]]) -> list[list[str]]:
    """Разворачивает rowspan/colspan: каждая строка получает значения объединённых ячеек."""
    grid: list[list[str]] = []
    pending: dict[int, tuple[str, int]] = {}  # колонка → (текст, сколько строк ещё занимает)
    for row in rows:
        out: list[str] = []
        col = 0
        cells = iter(row)
        while True:
            if col in pending:
                text, left = pending[col]
                out.append(text)
                if left <= 1:
                    del pending[col]
                else:
                    pending[col] = (text, left - 1)
                col += 1
                continue
            cell = next(cells, None)
            if cell is None:
                break
            text, rowspan, colspan = cell
            for _ in range(colspan):
                out.append(text)
                if rowspan > 1:
                    pending[col] = (text, rowspan - 1)
                col += 1
        grid.append(out)
    return grid


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def _parse_date(text: str) -> date | None:
    m = DATE_RE.search(text)
    if not m:
        return None
    d, mo, y = map(int, m.groups())
    try:
        return date(y, mo, d)
    except ValueError:
        return None


def parse_week_links(html: str) -> list[tuple[date, str]]:
    """Ссылки на недельные графики по городу Алматы: [(дата начала, url)], по возрастанию даты."""
    c = _Collector()
    c.feed(html)
    found: dict[str, date] = {}
    for text, href in c.links:
        m = WEEK_TITLE_RE.search(text)
        if m and href:
            start = _parse_date(m.group(1))
            if start:
                found[urljoin(BASE, href)] = start
    return sorted(((d, u) for u, d in found.items()), key=lambda x: x[0])


def parse_week(html: str) -> list[Outage]:
    """Строки графика. В строке может не быть колонки «Подразделение» (она объединена на несколько строк)."""
    c = _Collector()
    c.feed(html)
    result: list[Outage] = []
    for table in c.tables:
        grid = _grid(table)
        # колонки по заголовку; по умолчанию порядок как на сайте
        cols = {"unit": 0, "date": 1, "time": 2, "object": 3, "place": 5}
        start = 0
        for n, row in enumerate(grid):
            low = [v.lower() for v in row]
            if any("дата" in v for v in low) and any("место" in v or "улиц" in v for v in low):
                for i, v in enumerate(low):
                    if "подразделение" in v:
                        cols["unit"] = i
                    elif "дата" in v:
                        cols["date"] = i
                    elif "время" in v:
                        cols["time"] = i
                    elif "диспетчер" in v:
                        cols["object"] = i
                    elif "место" in v or "улиц" in v:
                        cols["place"] = i
                start = n + 1
                break
        for row in grid[start:]:
            if len(row) <= max(cols.values()):
                continue
            day = _parse_date(row[cols["date"]])
            place = row[cols["place"]]
            if day is None or not place or not TIME_RE.search(row[cols["time"]]):
                continue
            result.append(Outage(day=day, time=row[cols["time"]].replace(" ", ""),
                                 unit=row[cols["unit"]], object=row[cols["object"]], place=place))
    return result


def load_upcoming(today: date, weeks: int = 2) -> list[Outage]:
    """Скачивает последние недельные графики и возвращает отключения начиная с today."""
    links = parse_week_links(fetch(LIST_URL))
    outages: list[Outage] = []
    for _, url in links[-weeks:]:
        outages.extend(o for o in parse_week(fetch(url)) if o.day >= today)
    return outages
