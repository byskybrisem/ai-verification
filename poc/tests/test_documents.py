import unittest
from engine import requirements as req, source


class Documents(unittest.TestCase):
    def test_different_values(self):
        task, evidence = "Garantiyi belirt", "Garanti: 36 ay"
        result = source.check(task, "Garanti süresi 15 ay.", evidence)
        self.assertEqual(result[0]["status"], "CONTRADICTED")
        self.assertEqual(source.check(task, "Garanti 36 ay", evidence)[0]["status"], "VERIFIED")
        self.assertFalse(source.check(task, "Garanti 36 gün", evidence))

    def test_ambiguous(self):
        self.assertFalse(source.check("Garanti", "Garanti 9 ay", "Garanti süresi 9 ay veya 12 ay"))
        self.assertFalse(source.check("Onay durumu", "Onaylandı", "Onaylandı; onaylanmadı"))

    def test_json_types(self):
        task = "JSON: id ve active"
        for value in ["1", "null", "true,true", "false", 'true,"active":true']:
            output = '[{"id":43,"active":' + value + '}]'
            self.assertEqual(req.check(task, output, "ID 43 aktif")[0]["status"], "INCOMPLETE")

    def test_separate_checks(self):
        results = req.check("Alfabetik diz ve tekrarları çıkar", "Ada, Ada, Zeynep", "Zeynep, Ada")
        self.assertEqual([r["status"] for r in results], ["VERIFIED", "INCOMPLETE"])

    def test_missing_stock(self):
        result = req.check("Stok durumlarını listele", "Z: tükendi", "Ürünler: Z tükendi; W stokta")
        self.assertEqual(result[0]["status"], "INCOMPLETE")

    def test_different_mail(self):
        self.assertEqual(req.check("Sadece e-posta", "a@example.org",
                                   "b@example.org")[0]["status"], "CONTRADICTED")
