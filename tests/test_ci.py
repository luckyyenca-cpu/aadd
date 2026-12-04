import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


class CI(unittest.TestCase):
    def test_clean_candidate_and_external_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            outer=Path(tmp)
            repo=outer/'repo'
            repo.mkdir()
            def git(*args):
                return subprocess.check_output(['git','-c','user.name=Test','-c','user.email=test@example.invalid',
                                                '-c','commit.gpgsign=false',*args],cwd=repo).decode().strip()
            git('init','-q')
            git('commit','--allow-empty','-qm','baseline')
            base=git('rev-parse','HEAD')
            (repo/'README.md').write_text(encoding='utf-8', data='docs')
            git('add','README.md')
            git('commit','-qm','docs')
            head=git('rev-parse','HEAD')
            policy=outer/'checks.json'
            policy.write_text(encoding='utf-8', data=json.dumps({'checks':{'test':{'argv':[sys.executable,'-c','assert 2+2==4'],'executable_sha256':hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest()}}}))
            digest=hashlib.sha256(policy.read_bytes()).hexdigest()
            output=outer/'report.json'
            args=[sys.executable,'-B',str(ROOT/'runtime/trusted_ci.py'),'--commit',head,'--base',base,
                  '--policy',str(policy),'--policy-sha256',digest,'--output',str(output),'--run','local-1',
                  '--task','docs','--risk','R0','--execute-approved']
            run=subprocess.run(args,cwd=repo,capture_output=True)
            self.assertEqual(run.returncode,0,run.stderr)
            obj=json.loads(output.read_bytes())
            self.assertEqual(obj['commit'],head)
            self.assertEqual(obj['status'],'CHECKS_PASS')
            self.assertFalse(obj['release_authorized'])
            output.unlink()
            (repo/'README.md').write_text(encoding='utf-8', data='dirty')
            self.assertNotEqual(subprocess.run(args,cwd=repo,capture_output=True).returncode,0)
            self.assertFalse(output.exists())

