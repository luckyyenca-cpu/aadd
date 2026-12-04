import unittest,tempfile,pathlib,sys
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'runtime'))
import skill_audit,enforce
class RC4(unittest.TestCase):
 def test_inventory(self):
  with tempfile.TemporaryDirectory() as t:
   r=pathlib.Path(t); home=r/'home'; project=r/'project'
   for b in (home,project):
    p=b/'.agents/skills/example/SKILL.md'; p.parent.mkdir(parents=True); p.write_text(encoding='utf-8', data='same')
   x=skill_audit.inventory(project,home); self.assertEqual(len(x['exact_duplicate_candidates']),1); self.assertTrue(all(i['activation']=='UNKNOWN' for i in x['items']))
 @patch('enforce.changed_paths',return_value=['backend/auth.py'])
 @patch('enforce.verify.verify',return_value={'status':'PASS'})
 def test_escalate(self,v,c):
  x=enforce.enforce({},'docs','R0',['README.md']); self.assertEqual(x['route']['risk'],'R2'); self.assertFalse(x['release_authorized']); self.assertEqual(x['status'],'CHECKS_PASS')
 @patch('enforce.changed_paths',return_value=[])
 @patch('enforce.verify.verify',return_value={'status':'BLOCKED'})
 def test_block(self,v,c): self.assertEqual(enforce.enforce({},'test','R1',[])['status'],'BLOCKED')
