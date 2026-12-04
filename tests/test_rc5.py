import unittest,tempfile,pathlib,sys,subprocess,os
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'runtime'))
import skill_registry,route,enforce
class RC5(unittest.TestCase):
 def test_manifest(self):
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t); (p/'SKILL.md').write_text(encoding='utf-8', data='example'); (p/'hook.py').write_text(encoding='utf-8', data='pass')
   m=skill_registry.inspect(p); self.assertEqual(m['status'],'REVIEW_REQUIRED'); self.assertIn('executable_review',next(x for x in m['files'] if x['path']=='hook.py')['flags']); self.assertEqual(skill_registry.compare(p,m)['status'],'UNCHANGED'); (p/'SKILL.md').write_text(encoding='utf-8', data='changed'); self.assertEqual(skill_registry.compare(p,m)['status'],'CHANGED')
 def test_missing_skill(self):
  with tempfile.TemporaryDirectory() as t:
   with self.assertRaises(ValueError): skill_registry.inspect(t)
 def test_route(self): self.assertIn('skill-discovery',route.route('discover external skill')['selected'])
 def test_baseline(self):
  with tempfile.TemporaryDirectory() as t:
   old=os.getcwd(); os.chdir(t)
   try:
    def git(*a): return subprocess.check_output(['git',*a],stderr=subprocess.DEVNULL)
    git('init'); git('config','user.email','test@example.invalid'); git('config','user.name','Test'); pathlib.Path('README.md').write_text(encoding='utf-8', data='a'); git('add','.'); git('commit','-m','base'); base=git('rev-parse','HEAD').decode().strip(); pathlib.Path('auth.py').write_text(encoding='utf-8', data='pass'); git('add','.'); git('commit','-m','change'); self.assertIn('auth.py',enforce.changed_paths(base))
   finally: os.chdir(old)
