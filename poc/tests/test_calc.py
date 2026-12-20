import unittest

from engine import logic, numeric


class CalcTests(unittest.TestCase):
    def test_division_by_zero(self):
        r = numeric.check("Yüzde artışı hesapla", "%23", "Önce 0, sonra 85")
        self.assertEqual(r[0]['status'], "UNVERIFIED")

    def test_local_number(self):
        r = numeric.check("1.234,75 TL ve 34,50 TL topla", "1.269,25 TL", "1.234,75 TL, 34,50 TL")
        self.assertEqual(r[0]['status'], "VERIFIED")

    def test_discount_fix(self):
        t, e = "İndirim tutarını bul", "300 TL ürün %30 indirim tavan 40 TL"
        r = numeric.check(t, "90 TL", e)
        self.assertEqual(r[0]['status'], "CONTRADICTED")
        self.assertEqual(r[0]['fix'], "40 TL")
        self.assertEqual(numeric.check(t, r[0]['fix'], e)[0]['status'], "VERIFIED")

    def test_conflicting_values(self):
        r = numeric.check("20'den 80'e yüzde artış", "%300", "Önce 20 sonra 25")
        self.assertEqual(r[0]['status'], "UNVERIFIED")

    def test_age_threshold(self):
        for age, label in [(20, 'CONTRADICTED'), (21, 'VERIFIED'), (22, 'VERIFIED')]:
            r = logic.check("Yaş şartı", f"{age} yaşındaki uygundur", "21 yaş ve üzeri uygun")
            self.assertEqual(r[0]['status'], label)

    def test_rule_and_event(self):
        r = logic.check("Stok varsa ve ödeme başarılıysa sipariş onaylansın",
                        "Sipariş onaylanmalı, onaylandı", "Stok mevcut, ödeme başarılı")
        self.assertEqual([f['status'] for f in r], ["VERIFIED","UNVERIFIED"])
