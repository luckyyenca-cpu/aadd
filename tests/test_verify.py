import unittest,sys,pathlib
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'runtime'))
import verify
class VerifyTests(unittest.TestCase):
 @patch('verify.aadd.fingerprint',return_value='a')
 def test_missing(self,_): self.assertEqual(verify.verify({'checks':{}},'R2')['status'],'BLOCKED')
 @patch('verify.aadd.fingerprint',return_value='a')
 def test_pass(self,_): self.assertEqual(verify.verify({'checks':{'test':{'argv':[sys.executable,'-c','pass']}}},'R0')['status'],'PASS')
 @patch('verify.aadd.fingerprint',return_value='a')
 def test_fail(self,_): self.assertEqual(verify.verify({'checks':{'test':{'argv':[sys.executable,'-c','raise SystemExit(1)']}}},'R0')['status'],'BLOCKED')
 @patch('verify.aadd.fingerprint',side_effect=['a','b'])
 def test_changed(self,_): self.assertEqual(verify.verify({'checks':{'test':{'argv':[sys.executable,'-c','pass']}}},'R0')['status'],'BLOCKED')
