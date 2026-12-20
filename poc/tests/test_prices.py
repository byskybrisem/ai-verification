import unittest
from engine.numeric import check
from engine.reference import confirm


class Price(unittest.TestCase):
    def test_cross(self):
        for n, p in [(8,27),(6,13),(15,45)]:
            t, o, e = "Toplamı hesapla", "99 TL", f"{n} adet × {p} TL"
            fix = check(t,o,e)[0]["fix"]
            self.assertEqual(fix, f"{n*p} TL")
            self.assertTrue(confirm(t,o,e,fix))
            self.assertFalse(confirm(t,o,e,"98 TL"))
            self.assertFalse(confirm(t,o,e+" değil",fix))
            self.assertFalse(confirm(t,o,"5 adet × 3 TL",fix))

    def test_natural(self):
        t = "Toplam tutarı hesapla"
        e = "6 adet ürün, tanesi 30 TL, %25 indirim"
        self.assertEqual(check(t,"135 TL",e)[0]["status"],"VERIFIED")
        self.assertFalse(confirm(t,"180 TL",e,"135 TL"))

    def test_ref_time(self):
        args = ("4 saat 2 dakika kaç dakikadır?", "241 dakika", "1 saat = 60 dakika")
        self.assertTrue(confirm(*args,"242 dakika"))
        self.assertFalse(confirm(*args,"242 TL"))

    def test_conflicts(self):
        for t,o,e in [
            ("Toplamı hesapla","216 TL değil","8 adet × 27 TL"),
            ("Toplamı hesapla","216 TL","8 adet × 27 TL veya 10 TL"),
            ("8 adet × 27 TL","216 TL","8 adet × 26 TL"),
            ("Toplamı hesapla","216 USD","8 adet × 27 TL"),
            ("Toplamı hesapla","35 TL","8 adet 27 TL")]:
            self.assertEqual(check(t,o,e)[0]["status"],"UNVERIFIED")

