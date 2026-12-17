"""Названия улиц и микрорайонов из строк графика АЖК — для отдельных страниц сайта.

Строка графика пишется по-разному: «м-он Акжар, ул.Лашын, Амина Омирзакова»,
«ул.Жургенова 31,Нусупбекова 29/13», «ИП "Филимонов А.В." - ул.Макаренко, д.60».
Отсюда берём только названия: без номеров домов, организаций и сокращений.
"""
from __future__ import annotations

import re

from zharyk.match import _stem, words

# Род места → как писать в заголовке страницы.
KINDS = {
    "street": ("улица", "на улице"),
    "avenue": ("проспект", "на проспекте"),
    "district": ("микрорайон", "в микрорайоне"),
    "village": ("посёлок", "в посёлке"),
}
_KIND_OF = {"ул": "street", "улица": "street", "пр": "avenue", "пр-т": "avenue", "проспект": "avenue",
            "мкр": "district", "мкрн": "district", "м-он": "district", "микрорайон": "district",
            "п": "village", "пос": "village", "с/т": None}
_MARK = re.compile(r"(?<![А-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІі-])(м-он|мкрн|мкр|микрорайон|пр-т|проспект|пр|улица|ул|пос|п|с/т)"
                   r"(?![А-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІі-])\.?", re.I)
# Организации и пометки, а не улицы: «ИП ...», «ТОО "..."», «многоэтажные ж/дома»
_ORG = re.compile(r"\b(ИП|ТОО|АО|ПК|ПКСК|КСК|ГКП|ГККП|КГКП|КГУ|ГУ|РГП|ПХВ|РДТ|ГК|ф-л|филиал|многоэтажн\w*|ж/дома?|г\s*к|квартир\w*|жил\w*\s+дом\w*|помещени\w*|частн\w*\s+сектор)\b", re.I)
_CUT = re.compile(r"\bд\s*\.|\bдом\b|\bс\s+д\b|\bугол\b|\bуг\s*\.|\bоф\s*\.|\bкв\s*\.|(?:^|\s)\d", re.I)
_SIDES = {"юж", "зап", "сев", "вост", "южн", "западн", "северн", "восточн"}
_JUNK = {"квартал", "улица", "линия", "участок", "дачи", "город", "алматы", "район", "угол"}
# Слова-приставки к имени, без которых название то же самое: «Кабанбай батыра» = «Кабанбай б»
GENERIC = {"батыр", "б", "би", "хан", "хандар", "ата", "ана"}
_LETTERS = re.compile(r"[А-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІіA-Za-z]")


def _clean_name(text: str) -> str | None:
    text = _CUT.split(text, maxsplit=1)[0]
    parts = []
    for w in re.split(r"[\s.]+", text):
        w = w.strip(" -–—:()«»\"'")
        if not w or not _LETTERS.search(w):
            continue
        if len(w) == 1 or w.lower() in _SIDES:  # инициалы («С.Ашимова»), «юж ул.»
            continue
        if re.search(r"\d", w) and not re.fullmatch(r"[^\d]+-\d+", w):  # «УЧ173В», но «Айгерим-1» оставляем
            continue
        if w.isupper() and len(w) <= 5:  # сокращения: «УО», «РК»
            continue
        if not parts and re.match(r"Ул[А-ЯЁ]", w):  # «УлМайбороды» — пропущена точка
            w = w[2:]
        parts.append(w if parts else w[0].upper() + w[1:])
    name = " ".join(parts)
    letters = len(_LETTERS.findall(name))
    if letters < 4 or not any(len(p) >= 3 for p in parts):
        return None
    if all(p.lower() in _JUNK for p in parts):
        return None
    return name


def extract(place: str) -> list[tuple[str, str]]:
    """[(род места, название)] из строки графика, без повторов, в порядке появления."""
    text = re.sub(r'"[^"]*"|«[^»]*»', " ", place)
    text = re.sub(r"\bг\s*\.\s*Алматы\b", " ", text, flags=re.I)
    # «ж/дома» и «с/т» — иначе их разрежет по «/»
    text = re.sub(r"(многоэтажн\w*\s+)?ж/д(ома)?\b", " ", text, flags=re.I)
    text = re.sub(r"(?<![А-Яа-яЁё])с/т(?![А-Яа-яЁё])", ";садтов ", text, flags=re.I)
    found: list[tuple[str, str]] = []
    for seg in re.split(r"[;,/\\]|\s[-–—]\s", text):
        if _ORG.search(seg) or "садтов" in seg:
            continue
        pieces = _MARK.split(seg)
        kind = "street"
        # pieces: [текст, метка, текст, метка, текст ...]
        for i, piece in enumerate(pieces):
            if i % 2 == 1:
                kind = _KIND_OF.get(piece.lower(), "street")
                continue
            if kind is None:  # садовые товарищества (с/т) не берём
                kind = "street"
                continue
            name = _clean_name(piece)
            if name and (kind, name) not in found:
                found.append((kind, name))
            kind = "street"
    return found


def key(name: str) -> str:
    """Ключ страницы: основы слов без «батыр», «би» и т. п. «Карасай батыра» и «Карасай» — одно место."""
    stems = sorted({_stem(w) for w in words(name)})
    main = [s for s in stems if s not in GENERIC]
    return " ".join(main or stems)


def stems_of(key_: str) -> set[str]:
    return set(key_.split())


_TR = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяәғқңөұүһі",
               ["a", "b", "v", "g", "d", "e", "e", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r", "s",
                "t", "u", "f", "h", "ts", "ch", "sh", "sch", "", "y", "", "e", "yu", "ya", "a", "g", "k", "n",
                "o", "u", "u", "h", "i"]))


def slug(name: str) -> str:
    s = "".join(_TR.get(c, c) for c in name.lower())
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "place"
