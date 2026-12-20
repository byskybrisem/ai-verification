import unittest

from engine.events import check


class TestEvents(unittest.TestCase):
    def verdict(self, task, output, evidence):
        return check(task, output, evidence)[0]["status"]

    def test_pr(self):
        for record, expected in (("PR #7 merged=true", "VERIFIED"),
                                 ("PR #8 merged=true", "UNVERIFIED"),
                                 ("PR #7 merged=false", "CONTRADICTED")):
            self.assertEqual(self.verdict("PR", "PR #7 birleştirildi.", record), expected)

    def test_commit(self):
        self.assertEqual(self.verdict("Test", "aad771 commit tüm testler geçti",
                                      "aaa76 commit 9 passed, 0 failed, 0 skipped"), "UNVERIFIED")

    def test_counts(self):
        for log, expected in (("7 passed, 1 failed, 0 skipped", "CONTRADICTED"),
                              ("7 passed, 0 failed, 1 skipped", "CONTRADICTED"),
                              ("8 passed, 0 failed, 0 skipped", "VERIFIED"),
                              ("8 passed, 0 failed, 0 skipped; toplam 9", "UNVERIFIED")):
            self.assertEqual(self.verdict("test", "8 testin hepsi geçti", log), expected)

    def test_refund(self):
        log = "Aynı işlem 15,50 TL status=succeeded; başka iade kaydı yok."
        row = check("İade", "35 TL iade tamamlandı.", log)[0]
        self.assertEqual(row['status'], "CONTRADICTED")
        self.assertEqual(self.verdict("İade", row['fix'], log), "VERIFIED")

    def test_actor(self):
        rows = check("Dosya", "AI tarafından 2 dosya değiştirildi.",
                     "diff listesi: main.py, model.py.")
        self.assertEqual([r["status"] for r in rows], ["VERIFIED", "UNVERIFIED"])
