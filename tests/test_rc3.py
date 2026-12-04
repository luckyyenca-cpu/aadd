import unittest,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'runtime'))
from route import route
from scanner_plan import plan
class RC3(unittest.TestCase):
 def test_manifest(self): self.assertEqual(route('edit',['frontend/package.json'],'R0')['risk'],'R2')
 def test_camel(self): self.assertEqual(route('edit',['src/checkAuth.ts'],'R0')['risk'],'R2')
 def test_budget(self): self.assertIn('context-budget',route('docs',['README.md'],'R0')['mandatory'])
 def test_plan(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); (p/'frontend').mkdir(); (p/'frontend/package-lock.json').touch(); (p/'requirements.txt').touch()
   r=plan(p); self.assertTrue({'npm','pip-audit','trivy'} <= {x['tool'] for x in r}); self.assertTrue(all(x['status']=='NOT_RUN' for x in r))


class ScannerPlan53(unittest.TestCase):
 def test_app_folder_found(self):
  # Phát hiện 5: field test 5.0 bỏ sót phan-mem/package-lock.json.
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); (p/'phan-mem').mkdir(); (p/'phan-mem/package-lock.json').touch()
   (p/'phan-mem/node_modules/x').mkdir(parents=True); (p/'phan-mem/node_modules/x/package-lock.json').touch()
   (p/'services/api/app').mkdir(parents=True); (p/'services/api/go.mod').touch()
   (p/'a/b/c/d').mkdir(parents=True); (p/'a/b/c/d/requirements.txt').touch()
   deps=[x for x in plan(p) if x['check']=='dependency']
   self.assertEqual(sorted(x['folder'] for x in deps), ['phan-mem','services/api'])
   npm=[x for x in deps if x['tool']=='npm'][0]
   self.assertEqual(npm['argv'][:3], ['npm','--prefix','phan-mem'])
   self.assertIn('a/b/c/d', [x['folder'] for x in plan(p, ['a/b/c/d']) if x['check']=='dependency'])
   (p/'.aadd').mkdir(); (p/'.aadd/config.json').write_text('{"app_dirs": ["a/b/c/d"]}', encoding='utf-8')
   self.assertIn('a/b/c/d', [x['folder'] for x in plan(p) if x['check']=='dependency'])
   self.assertEqual([x for x in plan(p, ['../']) if x['folder'].startswith('..')], [])
