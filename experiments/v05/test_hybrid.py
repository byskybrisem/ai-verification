from hybrid import decide
from arithmetic import calculate
import unittest


class Tests(unittest.TestCase):
    def test_speech(self):
        for mode,e in [('REQUEST','Müşteri 24 ay garanti talep etti.'),('FORECAST','24 ay garanti bekleniyor.'),
                       ('RETRACTION','24 ay garanti bildirimi geri çekildi.'),('DENIAL','24 ay garanti haberini yalanladılar.'),
                       ('HYPOTHESIS','24 ay garanti olduğunu varsayalım.')]:
            o='Garanti 24 ay.'
            plan=[['ürün','garanti ay','EVENT','24',o],[['ürün','garanti ay',mode,'24',e]],None]
            r=decide(['Süre?',o,e],plan)
            self.assertTrue(r['covered'])
            self.assertEqual(r['status'],'UNVERIFIED')

    def test_reports(self):
        for e,mode in [('Ödeme tamamlandı mesajı hatalı.','DENIAL'),
                       ('Ödeme alınmayacak duyurusu geri çekildi.','RETRACTION'),
                       ('100 TL ödenecek bilgisi yanlıştır.','DENIAL')]:
            o='100 TL ödenecek.'
            r=decide(['Borç',o,e],[['hesap','borç','EVENT','100',o],
                                   [['hesap','borç',mode,'100' if '100' in e else None,e]],None])
            self.assertEqual(r['status'],'UNVERIFIED')
            self.assertTrue(r['covered'])

    def test_math(self):
        o,e='Tutar 39 TL.','3 adet, tanesi 13 TL'
        a=['x','tutar','ASSERTION','39',o]
        fs=[['x','adet','ASSERTION','3','3 adet'],['x','birim','ASSERTION','13','tanesi 13 TL']]
        for operand,status in [('13','VERIFIED'),('113','UNVERIFIED')]:
            self.assertEqual(decide(['tutar',o,e],[a,fs,['mul','3',operand]])['status'],status)
        fs[0][-1]='her biri'
        self.assertFalse(decide(['tutar',o,e],[a,fs,['mul','3','13']])['covered'])

    def test_logic(self):
        fs=[['x','koşul','EVENT',False,'a'],['x','koşul','EVENT',True,'b']]
        for op,b,out in [('and',False,False),('and',True,None),('or',True,True),('or',False,None)]:
            self.assertIs(calculate([op,b,None],fs)[0],out)

    def test_conflict(self):
        o='Yapıldı'
        a=['x','iş','EVENT',True,o]
        self.assertEqual(decide(['İş',o,'Yapıldı. Hayır'],[a,[a,['x','iş','EVENT',False,'Hayır']],None])['status'],'UNVERIFIED')
