import unittest
from engine.scope import mismatch


class ScopeTests(unittest.TestCase):
    def test_wrong_subject(self):
        for task, output, evidence in [
            ("Ürün A garantisini yaz", "Garanti 16 ay", "Ürün B: garanti 16 ay"),
            ("A ürününün garantisi", "Garanti 14 ay", "B ürünü: garanti 14 ay"),
            ("Müşteri Elif", "Başarılı", "Müşteri Deniz: başarılı"),
            ("İşlem #112", "Başarılı", "İşlem #113 başarılı"),
            ("Sürüm 3.2", "Sağlıklı", "Sürüm 3.3 sağlıklı"),
            ("15 Mart 2025", "Geçerli", "2025-03-17 geçerli"),
            ("Kurumsal garanti", "Garanti 6 ay", "Bireysel garanti 6 ay"),
            ("Prod", "Dağıtıldı", "Staging"),
        ]:
            with self.subTest(task):
                self.assertTrue(mismatch(task, output, evidence, "source"))

    def test_matching_scopes(self):
        self.assertFalse(mismatch("Ürün B garantisi", "Garanti 5 ay", "Ürün B: garanti 5 ay", "source"))
        self.assertFalse(mismatch("12 Mart 2025", "Geçerli", "2025-03-12 geçerli", "events"))
        self.assertFalse(mismatch("Ödeme ID: ab-789", "Başarılı", "Ödeme #ab-789 başarılı", "events"))
