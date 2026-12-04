import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'runtime'))
from route import route,CAT
class Routing(unittest.TestCase):
 def test_auth(self): self.assertEqual(route('sửa phân quyền',risk='R0')['risk'],'R2')
 def test_docs(self): self.assertEqual(route('docs',['README.md'],'R0')['risk'],'R0')
 def test_unknown(self): self.assertEqual(route('unknown',risk='R0')['risk'],'R1')
 def test_path(self): self.assertEqual(route('edit',['.github/workflows/a.yml'],'R0')['risk'],'R2')
 def test_extra(self): self.assertIn('engineering-performance',route('docs',['README.md'],'R0',['engineering-performance'])['selected'])
 def test_catalog(self):
  for v in CAT.values(): self.assertTrue((Path(__file__).resolve().parents[1]/v['path']).is_file())
