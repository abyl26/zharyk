"""Сайт ищет так же, как бот: сравниваем queryStems из site/app.js с zharyk/match.py (нужен node)."""
import json
import shutil
import subprocess
import unittest
from datetime import datetime
from pathlib import Path

from build_site import build
from tests.test_bot import WEEK
from zharyk.match import query_stems
from zharyk.notify import ALMATY

ROOT = Path(__file__).parent.parent
QUERIES = ["Абая 10", "ул. Сатпаева", "мкр Айгерим-1", "Айгерим 2", "Жаңа құрылыс", "Кок-Тобе",
           "пр. Аль-Фараби 77/7", "Карасай батыра", "Розы Баглановой", "Ёлочная", "САМАЛ-2", "ул.", "Abay"]


@unittest.skipUnless(shutil.which("node"), "node не установлен")
class SiteMatchesBot(unittest.TestCase):
    def test_query_stems_same(self):
        script = ("const m=require(process.argv[1]);"
                  "console.log(JSON.stringify(JSON.parse(process.argv[2]).map(m.queryStems)))")
        out = subprocess.run(["node", "-e", script, str(ROOT / "site" / "app.js"),
                              json.dumps(QUERIES, ensure_ascii=False)],
                             capture_output=True, text=True, encoding="utf-8", check=True).stdout
        self.assertEqual(json.loads(out), [query_stems(q) for q in QUERIES])


class PageTest(unittest.TestCase):
    def test_days_rendered_as_text(self):
        from build_site import fill, render_days
        html = render_days(WEEK)
        self.assertEqual(html.count("<details>"), 5)
        self.assertIn("Понедельник, 14 декабря", html)
        self.assertIn("Сатпаева", html)
        self.assertIn("&quot;КИМЭП&quot;", html)  # кавычки экранированы
        page = fill("a<!--DAYS-->old<!--/DAYS-->b", "DAYS", "new")
        self.assertEqual(page, "a<!--DAYS-->new<!--/DAYS-->b")


class BuildTest(unittest.TestCase):
    def test_data_has_stems(self):
        data = build(WEEK, datetime(2026, 12, 14, 9, 0, tzinfo=ALMATY))
        self.assertEqual(len(data["outages"]), 83)
        satp = [o for o in data["outages"] if "сатпаев" in o["stems"]]
        self.assertEqual(len(satp), 4)


if __name__ == "__main__":
    unittest.main()
