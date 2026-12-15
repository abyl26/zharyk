import unittest
from datetime import date, datetime
from pathlib import Path

from zharyk.azhk import parse_week, parse_week_links
from zharyk.db import DB
from zharyk.match import matches
from zharyk.notify import ALMATY, due, reply

FIX = Path(__file__).parent / "fixtures"
WEEK = parse_week((FIX / "week.html").read_text(encoding="utf-8"))


class ParseTest(unittest.TestCase):
    def test_week_links(self):
        links = parse_week_links((FIX / "list.html").read_text(encoding="utf-8"))
        self.assertGreater(len(links), 50)
        self.assertEqual(links[-1][0], date(2026, 12, 14))

    def test_all_rows_including_merged_cells(self):
        self.assertEqual(len(WEEK), 83)
        self.assertTrue(all(o.unit.startswith("РЭС-") for o in WEEK))
        # строки РЭС-6, где дата объединена на несколько строк
        self.assertTrue(any(o.unit == "РЭС-6" and "Кок-Тюбе" in o.place for o in WEEK))


class MatchTest(unittest.TestCase):
    def test_street_forms(self):
        self.assertTrue(matches("Абай", "Мынбаева, Айтиева, Абая, Ауэзова"))
        self.assertTrue(matches("ул. Сатпаева 22", "Сатпаева, Айманова"))
        self.assertTrue(matches("Жана курылыс", "м-он Алгабас, ул.Жаңа құрылыс"))
        self.assertTrue(matches("Достык 105", "пр. Достык, д.105/5-226а"))

    def test_microdistrict_number(self):
        self.assertTrue(matches("мкр Айгерим-1", "мкр. Айгерим-1 ул. Алматинская"))
        self.assertFalse(matches("Айгерим 2", "мкр. Айгерим-1 ул. Алматинская"))

    def test_all_words_needed(self):
        self.assertFalse(matches("Карасай батыра", "Кабанбай батыра, Желтоксан"))
        self.assertFalse(matches("Ленина", "Сатпаева, Айманова"))
        self.assertFalse(matches("ул.", "Сатпаева"))


class BotTest(unittest.TestCase):
    def setUp(self):
        self.db = DB(":memory:")
        self.db.replace_outages(WEEK)

    def test_add_address_shows_plan(self):
        text = reply(self.db, 1, "Сатпаева", date(2026, 12, 14))
        self.assertIn("Сохранил", text)
        self.assertIn("Сатпаева", text)
        self.assertEqual(self.db.addresses(1), ["Сатпаева"])

    def test_eve_and_morning_sent_once(self):
        reply(self.db, 1, "Сатпаева", date(2026, 12, 14))
        reply(self.db, 2, "Ленина", date(2026, 12, 14))
        # Сатпаева есть в графике 14, 15 и 18 декабря, 17-го — нет
        self.assertEqual(due(self.db, datetime(2026, 12, 16, 20, 0, tzinfo=ALMATY)), [])
        # 17 декабря 20:00 — предупреждение на 18-е, одно сообщение на оба отключения
        eve = due(self.db, datetime(2026, 12, 17, 20, 0, tzinfo=ALMATY))
        self.assertEqual([c for c, _ in eve], [1])
        self.assertIn("Завтра", eve[0][1])
        self.assertEqual(eve[0][1].count("⚡"), 2)
        self.assertEqual(due(self.db, datetime(2026, 12, 17, 21, 0, tzinfo=ALMATY)), [])
        self.assertEqual(due(self.db, datetime(2026, 12, 18, 3, 0, tzinfo=ALMATY)), [])
        morning = due(self.db, datetime(2026, 12, 18, 7, 5, tzinfo=ALMATY))
        self.assertEqual([c for c, _ in morning], [1])
        self.assertIn("сегодня", morning[0][1])

    def test_limits_and_clear(self):
        for i in range(5):
            reply(self.db, 1, f"Улица{i}а", date(2026, 12, 14))
        self.assertIn("до 5", reply(self.db, 1, "Абая", date(2026, 12, 14)))
        reply(self.db, 1, "/clear", date(2026, 12, 14))
        self.assertEqual(self.db.addresses(1), [])


if __name__ == "__main__":
    unittest.main()
