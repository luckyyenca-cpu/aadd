import unittest, tempfile, pathlib, sys, subprocess
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'runtime'))
import install, verify
class V5(unittest.TestCase):
 def test_preview(self):
  with tempfile.TemporaryDirectory() as d:
   install.install(d); self.assertEqual(list(pathlib.Path(d).iterdir()),[])
 def test_conflict(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'.aadd/runtime/aadd.py'; p.parent.mkdir(parents=True); p.write_text(encoding='utf-8', data='old')
   with self.assertRaises(ValueError): install.install(d,True)
   self.assertEqual(p.read_text(encoding='utf-8'),'old')
 @patch('verify.aadd.fingerprint',return_value='a')
 def test_invalid_command(self,_):
  self.assertEqual(verify.verify({'checks':{'test':{'argv':'echo pass'}}},'R0')['status'],'BLOCKED')
 @patch('verify.aadd.fingerprint',return_value='a')
 def test_missing_binary(self,_):
  self.assertEqual(verify.verify({'checks':{'test':{'argv':['aadd-nonexistent-binary-123']}}},'R0')['status'],'BLOCKED')
 @patch('verify.aadd.fingerprint',return_value='a')
 def test_timeout(self,_):
  self.assertEqual(verify.verify({'checks':{'test':{'argv':[sys.executable,'-c','import time; time.sleep(3)'],'timeout':1}}},'R0')['status'],'BLOCKED')
