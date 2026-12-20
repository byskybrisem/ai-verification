from http.client import HTTPConnection
import json
import unittest
from threading import Thread
from server import HOST, Handler, HTTPServer


class Routing(unittest.TestCase):
    def test_http(self):
        with HTTPServer((HOST,0),Handler) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            try:
                c=HTTPConnection(HOST,server.server_port,timeout=3)
                data=dict(task='Toplamı hesapla',ai_output='216 TL',evidence='8 adet × 27 TL',modules=['numeric'])
                def post(body):
                    c.request('POST','/verify',body,{'Content-Type':'application/json'})
                    r=c.getresponse()
                    return r.status,json.load(r)
                status,res=post(json.dumps(data))
                self.assertEqual(status,200)
                self.assertEqual([r['module'] for r in res['checks']],['numeric'])
                self.assertEqual(res['findings'][0]['status'],'VERIFIED')
                self.assertEqual(post(json.dumps(data)[:-1]+',"modules":[]}')[0],400)
                self.assertEqual(post(json.dumps(dict(data,modules=['source'])))[1]['supported'],False)
                c.close()
            finally:
                server.shutdown()
