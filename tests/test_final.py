import contextlib
import hashlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'runtime')]
import install
from packages import registry
from reports import validate
from state import transition
from route import route
from skill_audit import inventory
import verify


class Final(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def test_packages(self):
        source=self.root/'source'
        source.mkdir()
        store=self.root/'store'
        for version in ('1','2'):
            (source/'SKILL.md').write_text(encoding='utf-8', data=version)
            pin=registry(store,'stage','demo',version,source=source)['digest']
            with self.assertRaises(ValueError):
                registry(store,'approve','demo',version,'0'*64,reviewer='reader')
            with self.assertRaises(ValueError):
                registry(store,'install','demo',version,pin)
            registry(store,'approve','demo',version,pin,reviewer='reader')
            registry(store,'install' if version=='1' else 'update','demo',version,pin)
        self.assertEqual(registry(store,'rollback','demo')['version'],'1')
        p=Path(registry(store,'current','demo')['path'])/'SKILL.md'
        p.write_text(encoding='utf-8', data='changed')
        with self.assertRaises(ValueError):
            registry(store,'current','demo')

    def test_report_validation(self):
        self.assertEqual(validate('gitleaks',b'[]'),0)
        self.assertEqual(validate('gitleaks',b'[{}]'),1)
        for fmt in ('trivy-config','trivy-dependency','semgrep','gitleaks'):
            with self.subTest(fmt=fmt), self.assertRaises(ValueError):
                validate(fmt,b'{}')
        self.assertEqual(validate('semgrep',b'{"paths":{"scanned":["x"]},"errors":[],"results":[]}'),0)
        self.assertEqual(validate('trivy-config',b'{"SchemaVersion":2,"Results":[{"Class":"config","Target":"x","Misconfigurations":[{}]}]}'),1)

    @patch('verify.aadd.fingerprint',return_value='a')
    def test_report_from_subprocess(self,_):
        spec={'sast':{'argv':[sys.executable,'-c',"print('{}')"],'report':'semgrep'}}
        self.assertNotEqual(verify.verify({'checks':spec},'R1')['checks']['sast']['status'],'PASS')
        spec['sast']['argv'][-1]="print('{\"errors\":[],\"results\":[],\"paths\":{\"scanned\":[\"x\"]}}')"
        self.assertEqual(verify.verify({'checks':spec},'R1')['checks']['sast']['findings'],0)

    def test_state_and_pins(self):
        record=dict(status='CHECKS_PASS',before='a'*64,after='a'*64,checks={'test':{'status':'PASS','exit_code':0}},
                    risk='R0',task='T',commit='c'*40,baseline='b'*40,run='12',policy_sha256='d'*64)
        path=self.root/'report'
        path.write_bytes(json.dumps(record).encode())
        pins=dict(path=str(path),digest=hashlib.sha256(path.read_bytes()).hexdigest(),commit=record['commit'],
                  baseline=record['baseline'],run='12',policy=record['policy_sha256'])
        def move(state, evidence=None):
            transition(self.root/'db','T',state,'A','docs',record['commit'],'reviewed',evidence)
        move('Planned')
        with self.assertRaises(ValueError): move('Released',pins)
        for s in ('Approved','Implementing','Verifying'): move(s)
        with self.assertRaises(ValueError): move('Reviewing',{**pins,'run':'old'})
        for s in ('Reviewing','Ready','Released'): move(s,pins)
        with self.assertRaises(ValueError): move('Blocked')

    def test_route_dependencies(self):
        self.assertIn('skill-governance',route('discover external skill')['selected'])

    def test_inventory_conflict(self):
        project=self.root/'project'
        for name in ('.agents','.claude'):
            f=project/name/'skills/demo/SKILL.md'
            f.parent.mkdir(parents=True)
            f.write_text(encoding='utf-8', data=name)
        self.assertIn('demo',inventory(project,self.root)['same_name_different_content'])

    def test_install_restore(self):
        with contextlib.redirect_stdout(io.StringIO()):
            backup=install.install(self.root,True)
            self.addCleanup(shutil.rmtree,backup)
            self.assertIsNone(install.install(self.root,True,True))
            p=self.root/'.aadd/runtime/route.py'
            p.write_text(encoding='utf-8', data='user edit')
            with self.assertRaises(ValueError): install.restore(self.root,backup)
            p.write_bytes((ROOT/'runtime/route.py').read_bytes())
            install.restore(self.root,backup)
            self.assertFalse(p.exists())

