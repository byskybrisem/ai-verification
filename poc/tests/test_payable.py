import unittest
from engine.payable import assess


class PayableTests(unittest.TestCase):
    def test_obligation(self):
        for claim,proof,expected in [
            ('216 TL','8 adet × 27 TL. Sipariş iptal edildi, ödeme alınmayacak.','CONTRADICTED'),
            ('111 TL','Sipariş iptal edildi. Toplam 111 TL.','UNVERIFIED'),
            ('112 TL','Toplam 140 TL. 28 TL ödendi.','VERIFIED'),
            ('77 TL','Ödenecek tutar 77 TL. Ödeme alınmayacak.','UNVERIFIED'),
            ('8 TL','8 TL iade edildi.','UNVERIFIED'),
            ('0 TL','Sipariş tamamen ödendi.','VERIFIED'),
            ('10 TL','Koşul karşılanırsa ödenecek tutar 10 TL.','UNVERIFIED'),
            ('27 TL','Birim fiyat 27 TL.','UNVERIFIED')]:
            with self.subTest(proof=proof):
                r=assess('Ödenecek tutarı yaz.',claim,proof)
                self.assertEqual(r['status'],expected)
                self.assertEqual(r['quote'],proof)
