import unittest
from types import SimpleNamespace
from module05 import run_module

class Boundary(unittest.TestCase):
    def test_consent(self):
        req=SimpleNamespace(task='T',ai_output='C',evidence='E',modules=['semantic'])
        with self.assertRaises(PermissionError):
            run_module(req,complete=lambda *_: self.fail())
        req.modules=['logic']
        with self.assertRaises(ValueError):
            run_module(req,offline_plan=[])
    def test_untrusted_plan(self):
        req=SimpleNamespace(task='T',ai_output='C',evidence='E',modules=['semantic'])
        self.assertFalse(run_module(req,offline_plan={'status':'VERIFIED'})['covered'])
