import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'runtime')]
import install
import skill_dedupe as sd


def skill(base, name, desc, body='Nội dung.\n'):
    d = base / name
    d.mkdir(parents=True, exist_ok=True)
    (d / 'SKILL.md').write_text('---\nname: %s\ndescription: %s\n---\n%s' % (name, desc, body), encoding='utf-8')
    return d


class Dedupe(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t = Path(t.name)
        self.home, self.proj = self.t / 'home', self.t / 'proj'
        self.home.mkdir()
        self.proj.mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            install.install(self.home, True, codex=False, backup_dir=self.t / 'bk', suite=True)
        us = self.home / '.claude/skills'
        skill(us, 'aadd', 'Quy trình Agile AI-Driven Development bản cũ')
        skill(us, 'sprint-planner', 'Plan agile sprints, write user stories and acceptance criteria, run retro')
        skill(us, 'pr-reviewer', 'Code review for pull requests')
        skill(us, 'pdf-tools', 'Merge and split PDF files')
        skill(us, 'docker-helper', 'Write Dockerfile and docker compose, deploy containers')
        skill(self.proj / '.claude/skills', 'pdf-tools', 'Merge and split PDF files')
        skill(self.home / '.claude/plugins/cache/x/skills', 'tdd-flow', 'Test-driven development workflow with subagents')
        (self.home / 'CLAUDE.md').write_text('quy tắc của người dùng', encoding='utf-8')

    def plan(self):
        return sd.scan(self.proj, self.home)

    def act(self, plan, name, scope='user'):
        return next(x for x in plan['items'] if x['name'] == name and x['scope'] == scope)

    def test_recommendations(self):
        p = self.plan()
        self.assertEqual(self.act(p, 'aadd-v5')['action'], 'keep')
        self.assertEqual(self.act(p, 'aadd-verify')['action'], 'keep')
        self.assertEqual(self.act(p, 'aadd2-coder')['action'], 'keep')
        self.assertEqual(self.act(p, 'aadd')['action'], 'remove')
        self.assertEqual(self.act(p, 'sprint-planner')['action'], 'disable')
        self.assertEqual(self.act(p, 'pr-reviewer')['action'], 'review')
        self.assertEqual(self.act(p, 'pdf-tools')['action'], 'keep')
        self.assertEqual(self.act(p, 'pdf-tools', 'project')['action'], 'remove')
        self.assertEqual(self.act(p, 'docker-helper')['action'], 'keep')
        self.assertEqual(self.act(p, 'tdd-flow', 'plugin')['action'], 'plugin')
        self.assertFalse(any(x['path'].endswith('CLAUDE.md') for x in p['items']))
        self.assertGreater(p['tokens']['always_loaded_saved_if_applied'], 0)
        self.assertGreater(self.act(p, 'aadd-v5')['tokens_on_use'], self.act(p, 'aadd-v5')['tokens_always'])

    def test_two_aadd_versions_flagged(self):
        skill(self.proj / '.claude/skills', 'aadd-v5', 'Bản 5.0 cũ cài trong dự án')
        p = self.plan()
        self.assertEqual(self.act(p, 'aadd-v5')['action'], 'review')
        self.assertEqual(self.act(p, 'aadd-v5', 'project')['action'], 'review')

    def test_preview_apply_restore(self):
        p = self.plan()
        before = {x['path'] for x in p['items'] if x['action'] in ('disable', 'remove')}
        bk = self.t / 'backups'
        prev = sd.apply(p, backup_dir=bk)
        self.assertFalse(prev['applied'])
        self.assertTrue(all(Path(x).exists() for x in before))
        self.assertFalse(bk.exists())
        with self.assertRaises(ValueError):
            sd.apply(p, only={'K999'}, backup_dir=bk)
        keep_id = self.act(p, 'aadd-v5')['id']
        with self.assertRaises(ValueError):
            sd.apply(p, only={keep_id}, backup_dir=bk, execute=True)
        done = sd.apply(p, backup_dir=bk, execute=True)
        self.assertTrue(done['applied'])
        self.assertTrue(all(not Path(x).exists() for x in before))
        self.assertTrue((self.home / '.claude/skills/aadd-v5/SKILL.md').is_file())
        self.assertTrue((self.home / '.claude/skills/pdf-tools/SKILL.md').is_file())
        manifest = json.loads((Path(done['backup']) / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(len(manifest['entries']), len(before))
        self.assertTrue(all(e['state'] == 'moved' for e in manifest['entries']))
        self.assertFalse(sd.restore(done['backup'])['applied'])
        sd.restore(done['backup'], execute=True)
        self.assertTrue(all(Path(x).exists() for x in before))

    def test_changed_after_scan_is_refused(self):
        p = self.plan()
        (self.home / '.claude/skills/sprint-planner/SKILL.md').write_text('đã sửa', encoding='utf-8')
        prev = sd.apply(p, backup_dir=self.t / 'b2')
        self.assertTrue(any('đã đổi' in x for x in prev['problems']))
        with self.assertRaises(ValueError):
            sd.apply(p, backup_dir=self.t / 'b2', execute=True)
        self.assertTrue((self.home / '.claude/skills/aadd').is_dir())

    def test_backup_inside_skill_root_refused(self):
        with self.assertRaises(ValueError):
            sd.apply(self.plan(), backup_dir=self.home / '.claude/skills/bk')

    def test_tampered_plan_cannot_move_outside(self):
        p = self.plan()
        x = self.act(p, 'aadd')
        x['path'] = str(self.home / 'CLAUDE.md')
        x['sha256'] = sd.sha_tree(self.home / 'CLAUDE.md')
        self.assertTrue(any('ngoài thư mục' in s for s in sd.apply(p, backup_dir=self.t / 'b3')['problems']))

    def test_bundle_follows_main_skill(self):
        us = self.home / '.claude/skills'
        skill(us, 'turbo', 'Autonomous multi-agent orchestration with judge and overnight runs')
        skill(us, 'turbo-status', 'Show progress', 'Đọc trạng thái do /turbo ghi.\n')
        skill(us, 'turbo-notes', 'Take meeting notes')
        p = self.plan()
        self.assertEqual(self.act(p, 'turbo')['action'], 'disable')
        st = self.act(p, 'turbo-status')
        self.assertEqual((st['action'], st['bundle']), ('disable', 'turbo'))
        # Chỉ chung tiền tố, không gọi tới skill chính: chưa xác minh → review.
        self.assertEqual(self.act(p, 'turbo-notes')['action'], 'review')
        self.assertNotIn('turbo-notes', [Path(m['from']).name for m in sd.apply(p, backup_dir=self.t / 'b5')['moves']])
        # Gọi đúng tên bộ là người dùng xác nhận quan hệ.
        prev = sd.apply(p, only=['turbo'], backup_dir=self.t / 'b5')
        self.assertEqual(sorted(Path(m['from']).name for m in prev['moves']), ['turbo', 'turbo-notes', 'turbo-status'])

    def test_cli(self):
        out = self.t / 'plan.json'
        r = subprocess.run([sys.executable, str(ROOT / 'runtime/skill_dedupe.py'), 'scan', '--root', str(self.proj), '--home', str(self.home), '--out', str(out)],
                           capture_output=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('sprint-planner', r.stdout)
        self.assertIn('Token luôn nạp', r.stdout)
        r = subprocess.run([sys.executable, str(ROOT / 'runtime/skill_dedupe.py'), 'apply', '--plan', str(out), '--backup-dir', str(self.t / 'b4')],
                           capture_output=True, encoding='utf-8')
        self.assertFalse(json.loads(r.stdout)['applied'])
        self.assertTrue((self.home / '.claude/skills/aadd').is_dir())


if __name__ == '__main__':
    unittest.main()
