import json
import unittest
from unittest.mock import patch
from engine import AuditRequest, audit, verify, ManagedPlanner, CallableAdapter


class AuditTests(unittest.TestCase):
    def test_critical(self):
        for t,o,e in [
            ('B ürünü garantisi','B ürününün garantisi 24 ay','A ürünü garanti süresi 24 ay'),
            ('Atlas ürününün garantisi','Atlas garantisi 24 ay','Nova ürünü garanti 24 ay'),
            ('İade','100 TL iade tamamlandı','Aynı işlem değil, 100 TL status=succeeded'),
            ('İade','100 TL iade tamamlandı ve hesap silindi','Aynı işlem 100 TL status=succeeded'),
            ('PR','PR #12 birleştirildi','Örnek geçersiz kayıt PR #12 merged=true')]:
            with self.subTest(t=t,o=o):
                self.assertNotIn('VERIFIED',[x['status'] for x in verify(t,o,e)['findings']])

    def test_reference(self):
        args=('Toplamı hesapla','35 TL','8 adet × 27 TL')
        row=verify(*args)['findings'][0]
        self.assertEqual((row['status'],row['fix'],row['recheck_status']),('CONTRADICTED','216 TL','VERIFIED'))
        with patch.dict('engine.REGISTRY',numeric=(lambda *a: [dict(row,fix='35 TL')],None)):
            self.assertEqual(verify(*args)['findings'][0]['recheck_status'],'UNVERIFIED')

    def test_selected(self):
        r=audit(AuditRequest('PR','PR #3 birleştirildi','PR #3 merged=true',('website','numeric'),url='https://example.test'))
        self.assertEqual([x['state'] for x in r['checks']],['UNSUPPORTED','NOT_APPLICABLE'])
        self.assertFalse(r['supported'])
        with self.assertRaises(ValueError):
            verify('A','B','',modules=[])

    def test_mandatory(self):
        res=verify('PR','PR #3 birleştirildi','PR #3 merged=false',CallableAdapter(lambda x: []))
        self.assertEqual(res['findings'][0]['status'],'CONTRADICTED')

    def test_grounded(self):
        req=AuditRequest('B ürünü 12 Mart 2025 bireysel','B garantisi 12 ay','B garantisi 12 ay')
        for field,bad in [('task','A ürünü 12 Mart 2025 bireysel'),('task','B ürünü 13 Mart 2025 bireysel'),
                         ('task','B ürünü 12 Mart 2025'),('ai_output','B garantisi 12 yıl'),
                         ('evidence','B garantisi 15 ay'),('status','VERIFIED')]:
            with self.assertRaises(ValueError):
                audit(req,CallableAdapter(lambda _: [dict(req.fields(),module='source',operation='check',**{}) | {field:bad}]))

    def test_simulated_provider(self):
        req=AuditRequest('İndirimli fiyatı hesapla.','180 TL','250 TL üzerinden yüzde 20 indirim uygulanıyor.',('numeric',))
        def fake(system,data):
            fields=json.loads(data)
            fields.pop('modules')
            return json.dumps([dict(fields,module='numeric',operation='discount')])
        self.assertFalse(audit(req)['supported'])
        with self.assertRaises(PermissionError):
            audit(req,ManagedPlanner(fake))
        r=audit(req,ManagedPlanner(fake,allow_export=True,simulated=True))
        self.assertEqual(r['mode'],'simulation')
        self.assertEqual(r['findings'][0]['status'],'CONTRADICTED')
        self.assertEqual(r['findings'][0]['fix'],'200 TL')
