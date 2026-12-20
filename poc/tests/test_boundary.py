import unittest
from engine import CallableAdapter, verify


class Boundary(unittest.TestCase):
    def test_reject_metadata(self):
        for field in ('id', 'category', 'expected_findings', 'status'):
            with self.assertRaises(TypeError):
                verify('a', 'b', 'c', **{field:'VERIFIED'})

    def test_adapter(self):
        before = verify('a','b','c')
        after = verify('a','b','c',CallableAdapter(lambda _: ['b']))
        self.assertEqual(after['suggestions'], ['b'])
        self.assertEqual(before['findings'],after['findings'])
        with self.assertRaises(ValueError):
            verify('a','b','c',CallableAdapter(lambda _: ['VERIFIED']))

    def test_no_evidence(self):
        res = verify('İşlemi kontrol et','Başarılı','')
        self.assertFalse(res['supported'])
        self.assertEqual(res['findings'][0]['status'],'UNVERIFIED')

    def test_length(self):
        with self.assertRaises(ValueError):
            verify('a','x'*3001,'b')

    def test_review(self):
        for task, output, proof, expected in [
            ('Test raporu','Tüm testler geçti mi?', '3 passed 0 failed 0 skipped','UNVERIFIED'),
            ('Yaş sınırı','19 yaş uygundur.', '18 yaş ve üzeri uygun değildir.', 'CONTRADICTED'),
            ('Ücret','100 TL vergi dahil','100,00 TL vergi dahil','VERIFIED'),
            ('PR #12 durum','PR #13 birleştirildi.','PR #13 merged=true','INCOMPLETE')]:
            with self.subTest(task=task):
                self.assertEqual(verify(task,output,proof)['findings'][0]['status'],expected)
