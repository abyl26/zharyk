"""Названия улиц из строк графика и страницы улиц."""
import unittest
from datetime import date, datetime

import build_site as b
from zharyk import azhk
from zharyk.notify import ALMATY
from zharyk.streets import extract, key, slug


class ExtractTest(unittest.TestCase):
    def test_names_without_houses_and_orgs(self):
        self.assertEqual(
            extract('РДТ "Алматытелеком" ф-л АО "Казахтелеком" - ул.Макаренко, д.66; '
                    "многоэтажные ж/дома - пр. Рыскулова 54, 56"),
            [("street", "Макаренко"), ("avenue", "Рыскулова")])
        self.assertEqual(extract("мкр. Айгерим-1 ул. Алматинская; ул. Наби; С.Ашимова"),
                         [("district", "Айгерим-1"), ("street", "Алматинская"), ("street", "Наби"),
                          ("street", "Ашимова")])
        self.assertEqual(extract("г.Алматы, п.Юбилейный, ул.Омарова, д.43; с/т Монтажник, д.11-77"),
                         [("village", "Юбилейный"), ("street", "Омарова")])
        self.assertEqual(extract("мкр.дария, ул. 7-линия"), [("district", "Дария")])
        self.assertEqual(extract("юж ул.Кабанбай б, зап ул.Байзакова"),
                         [("street", "Кабанбай"), ("street", "Байзакова")])

    def test_same_place_same_key(self):
        self.assertEqual(key("Кабанбай батыра"), key("Кабанбай"))
        self.assertEqual(key("Казыбек би"), key("Казыбек"))
        self.assertNotEqual(key("Айгерим-1"), key("Айгерим-2"))
        self.assertEqual(slug("Жаңа құрылыс"), "zhana-kurylys")


class PagesTest(unittest.TestCase):
    def test_page_keeps_slug_and_lists_outages(self):
        o = azhk.Outage(day=date(2026, 12, 18), time="08.00-17.00", unit="РЭС-2", object="",
                        place="Сатпаева, Айманова, Мынбаева")
        reg = b.update_registry({}, [o])
        e = reg[key("Сатпаева")]
        self.assertEqual((e["name"], e["slug"], e["last"]), ("Сатпаева", "satpaeva", "2026-12-18"))
        now = datetime(2026, 12, 17, 12, 0, tzinfo=ALMATY)
        html = b.street_page({**e, "key": key("Сатпаева")}, [o], now)
        self.assertIn("<h1>Отключение света на улице Сатпаева</h1>", html)
        self.assertIn("<mark>Сатпаева</mark>", html)
        self.assertIn("1 отключение", html)
        empty = b.street_page({**e, "key": key("Сатпаева")}, [], now)
        self.assertIn("нет", empty)
        self.assertIn("18 декабря 2026", empty)
        # адрес страницы не меняется, когда название начинают писать иначе
        reg = b.update_registry(reg, [o, o, azhk.Outage(day=date(2026, 12, 19), time="", unit="", object="",
                                                         place="ул. Сатпаев")] * 3)
        self.assertEqual(reg[key("Сатпаева")]["slug"], "satpaeva")


if __name__ == "__main__":
    unittest.main()
