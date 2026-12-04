import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'runtime')]
import install
import models
from eval import check_judge, check_triage
from route import CAT, route

GOOD = """# Judge: S-1 vòng 1
Seat: kỹ sư trực sự cố
Judge: opus | Builder: sonnet

## Suspicions
- S1 Làm tròn sai. Proof: `pytest -k round` 4 passed. Result: holds
- S2 Gửi hai lần. Proof: `node double.mjs` in 2 đơn. Result: broken
- S3 Input rỗng. Proof: tests/test_empty.py pass. Result: holds
- S4 Unicode. Proof: `pytest -k unicode` 2 passed. Result: holds
- S5 Mất mạng. Proof: src/api/client.ts dòng 40 có retry. Result: holds

## Findings
- F1 [major] Gửi hai lần tạo hai đơn (S2)

## Fixes
- S2 sửa ở a1b2c3d, `node double.mjs` in 1 đơn

Verdict: fixed
Ready to ship: no
"""


class Models(unittest.TestCase):
    def cfg(self, **kw):
        base = {'plan': 'pro', 'roles': {}, 'avoid': []}
        base.update(kw)
        return base

    def test_plan_defaults(self):
        self.assertEqual(models.pick('coder', config=self.cfg())['model'], 'sonnet')
        self.assertEqual(models.pick('coder', config=self.cfg(plan='max'))['model'], 'opus')
        self.assertEqual(models.pick('coder', config=self.cfg(plan='can-bang'))['model'], 'opus')

    def test_r2_floor_and_r0_quick(self):
        self.assertEqual(models.pick('coder', 'R2', config=self.cfg())['model'], 'opus')
        self.assertEqual(models.pick('coder', 'R0', config=self.cfg())['model'], 'haiku')
        self.assertEqual(models.pick('coder', 'R1', points=1, config=self.cfg())['model'], 'sonnet')
        self.assertEqual(models.pick('doc-writer', 'R1', points=1, config=self.cfg(plan='ultra'))['model'], 'sonnet')

    def test_escalation_respects_cap(self):
        self.assertEqual(models.pick('coder', attempt=3, config=self.cfg())['model'], 'opus')
        self.assertEqual(models.pick('coder', 'R2', attempt=3, config=self.cfg())['model'], 'opus')
        self.assertEqual(models.pick('coder', attempt=3, config=self.cfg(plan='max'))['model'], 'fable')

    def test_judge_differs_from_builder(self):
        r = models.pick('judge', builder='opus', config=self.cfg())
        self.assertNotEqual(r['model'], 'opus')
        self.assertFalse(r['self_review'])
        r = models.pick('judge', builder='sonnet', config=self.cfg(roles={'judge': 'sonnet'}, avoid=['opus']))
        self.assertTrue(r['self_review'])
        with self.assertRaises(ValueError):
            models.pick('judge', config=self.cfg())

    def test_user_pin_wins(self):
        r = models.pick('coder', 'R2', attempt=5, config=self.cfg(roles={'coder': 'haiku'}))
        self.assertEqual(r['model'], 'haiku')

    def test_config_files(self):
        with tempfile.TemporaryDirectory() as t:
            home, proj = Path(t) / 'home', Path(t) / 'proj'
            models.write_config(models.config_paths(proj, home)[0], plan='max', roles=['doc-writer=sonnet'])
            models.write_config(models.config_paths(proj, home)[1], roles=['coder=haiku'])
            c = models.load_config(proj, home)
            self.assertEqual((c['plan'], c['roles']), ('max', {'doc-writer': 'sonnet', 'coder': 'haiku'}))
            models.write_config(models.config_paths(proj, home)[1], roles=['coder=clear'])
            self.assertNotIn('coder', models.load_config(proj, home)['roles'])
            with self.assertRaises(ValueError):
                models.write_config(models.config_paths(proj, home)[1], roles=['coder=gpt'])


class Eval(unittest.TestCase):
    def test_good_file_passes(self):
        r = check_judge(GOOD)
        self.assertEqual(r['status'], 'PASS', r['errors'])
        self.assertFalse(r['self_review'])

    def test_missing_proof_and_count(self):
        bad = GOOD.replace('Proof: `pytest -k round` 4 passed.', 'Proof: tôi nhớ là ổn.')
        self.assertIn('S1', ' '.join(check_judge(bad)['errors']))
        self.assertEqual(check_judge(GOOD, min_items=8)['status'], 'FAIL')

    def test_unfixed_broken_needs_work(self):
        bad = GOOD.replace('- S2 sửa ở a1b2c3d, `node double.mjs` in 1 đơn\n', '')
        self.assertEqual(check_judge(bad)['status'], 'FAIL')
        self.assertEqual(check_judge(bad.replace('Verdict: fixed', 'Verdict: needs-work'))['status'], 'PASS')

    def test_clean_look_needs_recheck(self):
        clean = GOOD.replace('Result: broken', 'Result: holds').replace('Verdict: fixed', 'Verdict: holds')
        clean = clean.replace('- S2 sửa ở a1b2c3d, `node double.mjs` in 1 đơn\n', '').replace('- F1 [major] Gửi hai lần tạo hai đơn (S2)\n', '')
        self.assertEqual(check_judge(clean)['status'], 'FAIL')
        recheck = '\n## Recheck\nSeat: tester săn bug\n' + ''.join(
            '- R%d Thử khó hơn %d. Proof: `pytest -k hard%d` pass. Result: holds\n' % (i, i, i) for i in (1, 2, 3))
        self.assertEqual(check_judge(clean + recheck)['status'], 'PASS', check_judge(clean + recheck)['errors'])

    def test_ship_yes_needs_counterargument(self):
        text = GOOD.replace('Ready to ship: no', 'Ready to ship: yes')
        self.assertEqual(check_judge(text)['status'], 'FAIL')
        self.assertEqual(check_judge(text + 'Không ship vì: thử double-submit, đã sửa ở a1b2c3d\n')['status'], 'PASS')

    def test_self_review_must_be_labeled(self):
        same = GOOD.replace('Judge: opus | Builder: sonnet', 'Judge: sonnet | Builder: sonnet')
        self.assertEqual(check_judge(same)['status'], 'FAIL')
        self.assertTrue(check_judge(same + 'Ghi chú: self-review\n')['self_review'])

    def test_triage(self):
        findings = '- F1 [blocker] a\n- F2 [minor] b\n'
        self.assertEqual(check_triage(findings, 'F1 accept. sửa ở a1b2c3d\nF2 defer. cần backend, S-019\n')['status'], 'PASS')
        self.assertEqual(check_triage(findings, 'F1 defer. sau, a1b2c3d\nF2 accept. ok\n')['status'], 'FAIL')
        self.assertIn('F2', ' '.join(check_triage(findings, 'F1 accept. a1b2c3d\n')['errors']))
        warn = check_triage(findings, 'F1 reject. `pytest` pass\nF2 reject. ảnh shots/a.png\n')
        self.assertTrue(warn['warnings'])


class Routing51(unittest.TestCase):
    def test_common_words_not_r2(self):
        for task in ('cập nhật config prettier', 'tối ưu token budget prompt', 'đổi key trong dict'):
            self.assertEqual(route(task, ['src/a.py'])['risk'], 'R1', task)

    def test_unaccented_vietnamese(self):
        self.assertEqual(route('sua phan quyen', ['src/a.py'])['risk'], 'R2')
        self.assertEqual(route('them api key cho stripe')['risk'], 'R2')

    def test_self_eval_mandatory(self):
        self.assertIn('qa-self-eval', route('fix', ['src/a.py'])['mandatory'])
        self.assertNotIn('qa-self-eval', route('docs', ['README.md'], 'R0')['mandatory'])


class PromptIntegrity(unittest.TestCase):
    """Những lỗi mà unit test runtime không bắt được: đường dẫn và tên trong prompt."""

    def test_agents_point_to_existing_policy(self):
        for f in (ROOT / 'claude/agents').glob('*.md'):
            text = f.read_text(encoding='utf-8')
            self.assertNotIn('aadd-v2', text, f.name)
            for rel in re.findall(r'\.claude/skills/([\w-]+/core/[\w.]+)', text):
                self.assertTrue((ROOT / 'claude/skills' / rel).is_file(), (f.name, rel))

    def test_skill_references_exist(self):
        skill = ROOT / 'claude/skills/aadd-v5'
        text = (skill / 'SKILL.md').read_text(encoding='utf-8')
        for rel in set(re.findall(r'`(core/[\w.]+)`', text)):
            self.assertTrue((skill / rel).is_file(), rel)
        for rel in set(re.findall(r'\.aadd/(runtime/[\w.]+\.py|modules/[\w.-]+\.md)', text)):
            src = ROOT / rel
            self.assertTrue(src.is_file(), rel)
        for agent in set(re.findall(r'`(aadd2-[\w-]+)`', text)):
            self.assertTrue((ROOT / 'claude/agents' / (agent + '.md')).is_file(), agent)

    def test_no_leftovers(self):
        for f in list((ROOT / 'claude').rglob('*.md')) + list((ROOT / 'codex').rglob('*.md')):
            text = f.read_text(encoding='utf-8')
            for bad in ('runner không được cung cấp', 'CommitPerStory', 'skill `aadd`', '/aadd …', 'Code aadd2', 'ScheduleWakeup', 'CronCreate'):
                self.assertNotIn(bad, text, (f, bad))

    def test_core_copies_identical(self):
        for f in (ROOT / 'core').glob('*.md'):
            for copy in (ROOT / 'claude/skills/aadd-v5/core', ROOT / 'codex/skills/aadd-v5/core'):
                self.assertEqual(f.read_bytes(), (copy / f.name).read_bytes(), (copy, f.name))

    def test_catalog_paths_exist(self):
        for key, spec in CAT.items():
            self.assertTrue((ROOT / spec['path']).is_file(), key)

    def test_frontmatter(self):
        for f in list((ROOT / 'claude/agents').glob('*.md')) + [ROOT / 'claude/skills/aadd-v5/SKILL.md', ROOT / 'codex/skills/aadd-v5/SKILL.md']:
            head = f.read_text(encoding='utf-8').split('---')[1]
            self.assertRegex(head, r'(?m)^name: [\w-]+$', f)
            self.assertRegex(head, r'(?m)^description: .{20,}', f)


class Installer51(unittest.TestCase):
    def test_no_codex_and_backup_dir(self):
        with tempfile.TemporaryDirectory() as t:
            root, backups = Path(t) / 'p', Path(t) / 'b'
            root.mkdir()
            with contextlib.redirect_stdout(io.StringIO()):
                backup = install.install(root, True, False, codex=False, backup_dir=backups)
            self.assertTrue(backup.is_relative_to(backups.resolve()))
            self.assertFalse((root / '.agents').exists())
            self.assertTrue((root / '.aadd/runtime/models.py').is_file())

    def test_upgrade_from_final_candidate(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t) / 'p'
            target = root / '.claude/agents/aadd2-coder.md'
            target.parent.mkdir(parents=True)
            fc = json.loads((ROOT / 'baseline-hashes.json').read_text(encoding='utf-8'))['files']['.claude/agents/aadd2-coder.md']
            self.assertGreaterEqual(len(fc), 1)
            target.write_text(encoding='utf-8', data='user edit')
            with self.assertRaises(ValueError), contextlib.redirect_stdout(io.StringIO()):
                install.install(root, False, True)

    def test_stale_lock_message(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / '.aadd-installer.lock').write_text(encoding='utf-8', data='123')
            with self.assertRaisesRegex(ValueError, 'xóa file'):
                install.install(t, True)


if __name__ == '__main__':
    unittest.main()
