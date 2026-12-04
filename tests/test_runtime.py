import unittest, tempfile, os, subprocess, pathlib, sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'runtime'))
import aadd
class Tests(unittest.TestCase):
 def test_gate(self):
  e={'risk':'R0','fingerprint':'x','checks':{k:{'status':'PASS','reference':'log'} for k in ['test','review']},'approval':{'fingerprint':'x','reference':'human'}}
  self.assertEqual(aadd.gate(e,'x'),[]); self.assertTrue(aadd.gate(e,'y')); e['risk']='R2'; self.assertTrue(aadd.gate(e,'x'))
 def test_repo(self):
  old=os.getcwd()
  with tempfile.TemporaryDirectory() as d:
   try:
    os.chdir(d); subprocess.run(['git','init','-q'],check=True); subprocess.run(['git','-c','user.name=T','-c','user.email=t@example.test','commit','--allow-empty','-qm','init'],check=True)
    f=pathlib.Path('x'); f.write_text(encoding='utf-8', data='a'); h=aadd.fingerprint(); f.write_text(encoding='utf-8', data='b'); self.assertNotEqual(h,aadd.fingerprint()); aadd.lock('A',['src']);
    with self.assertRaises(ValueError): aadd.lock('B',['src/x'])
    aadd.lock('B',['other'])
   finally: os.chdir(old)
if __name__=='__main__': unittest.main()
