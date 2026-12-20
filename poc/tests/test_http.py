import unittest
import json
from http.client import HTTPConnection
from threading import Thread
from server import HTTPServer, HOST, Handler


class Local(unittest.TestCase):
    def test_ui(self):
        with HTTPServer((HOST,0),Handler) as s:
            Thread(target=s.serve_forever, daemon=True).start()
            try:
                c = HTTPConnection(HOST,s.server_port,timeout=3)
                c.request('GET','/')
                self.assertIn(b'name="ai_output"',c.getresponse().read())
                data = dict(task='3 saat 14 dakika kaç dakikadır?',ai_output='145 dakika.',evidence='1 saat = 60 dakika.')
                headers = {'Content-Type':'application/json'}
                c.request('POST','/verify',json.dumps(data), headers)
                f=json.load(c.getresponse())['findings'][0]
                self.assertEqual((f['status'], f['fix'], f['recheck_status']), ('CONTRADICTED','194 dakika','VERIFIED'))
                c.request('POST','/verify',json.dumps(data),dict(headers, Origin='https://other.test'))
                self.assertEqual(c.getresponse().status,403)
                c.request('GET','/inputs.json')
                self.assertEqual(c.getresponse().status,404)
                c.close()
            finally:
                s.shutdown()
