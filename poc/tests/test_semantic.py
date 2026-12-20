import json
import unittest
from engine import audit,verify,AuditRequest,SemanticPlanner

class Semantics(unittest.TestCase):
    def test_regressions(self):
        for t,o,e in [
            ('Garanti süresi','Garanti 24 ay','Garanti 24 ay sonra başlar'),
            ('Ücret','Yıllık 600 TL vergi dahil','Aylık 600 TL vergi dahil'),
            ('Ödenecek tutarı hesapla','216 TL','8 adet × 27 TL. Sipariş iptal edildi, ödeme alınmayacak.'),
            ('Garanti süresi','Garanti 24 ay','Yalnızca ek garanti paketi satın alındığında garanti 24 ay'),
            ('V2.1 garanti süresi','Garanti 24 ay','V1.1 garanti 24 ay'),
            ('Ali için garanti süresi','Garanti 24 ay','Ayşe için garanti 24 ay'),
            ('Garanti süresi','Garanti 24 ay','Garanti 24 ay. Garanti 36 ay.'),
            ('Garanti süresi','Garanti 24 ay','')]:
            for mods in (['semantic'],['numeric','source'],['numeric'],['source']):
                with self.subTest(t=t,o=o,e=e,mods=mods):
                    self.assertFalse(any(f['status']=='VERIFIED' for f in verify(t,o,e,modules=mods)['findings']))

    def test_multi(self):
        e='Garanti 12 ay. Aylık ücret 80 TL.'
        rows=verify('Garanti ve ücret','Garanti 12 ay. Aylık ücret 50 TL.',e)['findings']
        self.assertEqual([r['status'] for r in rows],['VERIFIED','CONTRADICTED'])
        for r in rows:
            for ref in r['refs']:
                self.assertEqual(e[ref['start']:ref['end']],ref['quote'])

    def test_plan(self):
        req=AuditRequest('Garanti süresi','Garanti 2 yıl','Garanti 24 ay')
        frame=dict(entity='',attribute='warranty.duration',value='2',unit='yıl',time='',condition='',negated=False,tax='')
        fact=dict(frame,value='24',unit='ay')
        p=dict(claim_ref=dict(start=0,end=13,quote=req.ai_output),frame=frame,
               refs=[dict(start=0,end=13,quote=req.evidence)],facts=[fact])
        planner=SemanticPlanner(lambda *_:json.dumps([p]),allow_export=True,simulated=True)
        self.assertEqual(audit(req,planner)['findings'][0]['status'],'VERIFIED')
        fact['attribute']='warranty.other'
        self.assertEqual(audit(req,planner)['findings'][0]['status'],'UNVERIFIED')
        p['refs'][0]['end']=12
        with self.assertRaises(ValueError):
            audit(req,planner)

    def test_expert_review(self):
        for task,claim,proof in [
            ('Garantiyi bildir','Alpha garantisi 12 ay','Beta garantisi 12 ay'),
            ('Yıllık ücret','Aylık ücret 55 TL','Aylık ücret 55 TL'),
            *[('Garanti süresi','Garanti 24 ay','Garanti 24 ay '+x) for x in
              ('sürmez',', üyeliğe bağlı','sürebilir','(üyelik gerekirse)',', satış gerçekleşmezse iptal edilir')],
            ('Ödenecek tutar','Ödenecek tutar 216 TL','Ödenecek tutar 216 TL. 100 TL ödendi.'),
            ('Ödenecek tutar','Ödenecek tutar 216 TL','Fatura toplamı 50 TL. Ödenecek tutar 216 TL.')]:
            with self.subTest(proof=proof):
                self.assertNotIn('VERIFIED',[r['status'] for r in verify(task,claim,proof)['findings']])

    def test_full_qualifier_join(self):
        for other in ('doğu bölgesi','batı bölgesi özel','batı bölgesi 2022'):
            e=f'{other} için aylık ücret 42 TL.'
            args=('batı bölgesi için ücret','batı bölgesi için aylık ücret 42 TL')
            self.assertEqual(verify(*args,e)['findings'][0]['status'],'UNVERIFIED')
            self.assertEqual(verify(*args,e+' batı bölgesi için aylık ücret 62 TL.')['findings'][0]['status'],'CONTRADICTED')

    def test_roles_and_variants(self):
        for t,c,e in [
            ('Sadece muhasebe e-postasını yaz','a@example.test','Destek adresi a@example.test'),
            ('Basic aboneliğinin aylık bedeli','Basic aylık 38 TL','Basic Silver aylık 38 TL')]:
            self.assertEqual(verify(t,c,e)['findings'][0]['status'],'UNVERIFIED')
        for claim,label in [('98 TL','VERIFIED'),('14 TL','CONTRADICTED')]:
            r=verify('Ödenecek tutar',claim,'7 adet × 14 TL ödenecek, ek ücret yok.')['findings'][0]
            self.assertEqual(r['status'],label)
            self.assertIn('98 TL',r['reason'])
