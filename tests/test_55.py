import contextlib
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'runtime'), str(ROOT / 'suite/runtime')]
import gate
import install
import skill_dedupe as sd


def skill(base, name, desc, body='Nội dung.\n'):
    d = base / name
    d.mkdir(parents=True, exist_ok=True)
    (d / 'SKILL.md').write_text('---\nname: %s\ndescription: %s\n---\n%s' % (name, desc, body), encoding='utf-8')
    return d


class Home(unittest.TestCase):
    BASE = 'neutral'
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t = Path(t.name) / self.BASE
        self.home, self.proj = self.t / 'home', self.t / 'proj'
        us = self.home / '.claude/skills'
        skill(us, 'aadd-v5', 'AADD')
        skill(us, 'aadd', 'AADD cũ')
        skill(us, 'sprint-planner', 'Plan agile sprints, write user stories and acceptance criteria, run retro')
        skill(us, 'pdf-tools', 'Merge and split PDF files')
        self.proj.mkdir()

    def item(self, plan, name, client='claude', scope='user'):
        return next(x for x in plan['items'] if x['name'] == name and x['client'] == client and x['scope'] == scope)


class OnlyTypo(Home):
    # Phát hiện 1: tên gõ sai trong --only từng thành "chọn tất cả".
    def test_typo_name_stops_before_moving(self):
        p = sd.scan(self.proj, self.home)
        for only in (['sprint-planer'], ['aadd', 'sprint-planer'], [''], []):
            with self.assertRaises(ValueError, msg=only):
                sd.apply(p, only=only, backup_dir=self.t / 'bk', execute=True)
        self.assertTrue((self.home / '.claude/skills/aadd').is_dir())
        self.assertTrue((self.home / '.claude/skills/sprint-planner').is_dir())
        self.assertFalse((self.t / 'bk').exists())
        moved = sd.apply(p, only=['aadd'], backup_dir=self.t / 'bk', execute=True)
        self.assertEqual([Path(m['from']).name for m in moved['moves']], ['aadd'])
        self.assertTrue((self.home / '.claude/skills/sprint-planner').is_dir())


class Journal(Home):
    # Phát hiện 2: nhật ký trước khi chuyển, kiểm hash và đường dẫn khi khôi phục.
    def test_interrupted_apply_can_be_restored_and_resumed(self):
        p = sd.scan(self.proj, self.home)
        real = shutil.move
        calls = []

        def crash(src, dst):
            calls.append(src)
            if len(calls) == 2:
                raise KeyboardInterrupt('ngắt giữa chừng')
            return real(src, dst)
        with mock.patch.object(sd.shutil, 'move', crash), self.assertRaises(KeyboardInterrupt):
            sd.apply(p, backup_dir=self.t / 'bk', execute=True)
        backup = next((self.t / 'bk').iterdir())
        states = [e['state'] for e in json.loads((backup / 'manifest.json').read_text(encoding='utf-8'))['entries']]
        self.assertEqual(states, ['moved', 'moving'])
        # Tiếp tục: scan lại thấy mục còn lại, gỡ nốt.
        p2 = sd.scan(self.proj, self.home)
        sd.apply(p2, backup_dir=self.t / 'bk2', execute=True)
        self.assertFalse((self.home / '.claude/skills/aadd').exists())
        self.assertFalse((self.home / '.claude/skills/sprint-planner').exists())
        # Khôi phục bản sau trước (nó giữ mục bị ngắt), rồi bản đầu: mục 'moving' đã về chỗ cũ nên được bỏ qua.
        sd.restore(next((self.t / 'bk2').iterdir()), execute=True)
        r = sd.restore(backup, execute=True)
        self.assertTrue(r['applied'])
        self.assertTrue(r['skipped'])
        self.assertTrue((self.home / '.claude/skills/aadd/SKILL.md').is_file())
        self.assertTrue((self.home / '.claude/skills/sprint-planner/SKILL.md').is_file())

    def test_restore_checks_hash_and_paths(self):
        p = sd.scan(self.proj, self.home)
        done = sd.apply(p, only=['aadd'], backup_dir=self.t / 'bk', execute=True)
        backup = Path(done['backup'])
        mf = backup / 'manifest.json'
        good = mf.read_text(encoding='utf-8')
        (Path(done['moves'][0]['to']) / 'SKILL.md').write_text('bị sửa trong sao lưu', encoding='utf-8')
        self.assertIn('SHA-256', ' '.join(sd.restore(backup)['problems']))
        with self.assertRaises(ValueError):
            sd.restore(backup, execute=True)
        data = json.loads(good)
        data['entries'][0]['from'] = str(self.home / 'CLAUDE.md')
        mf.write_text(json.dumps(data), encoding='utf-8')
        self.assertIn('không phải thư mục skill', ' '.join(sd.restore(backup)['problems']))
        data = json.loads(good)
        data['entries'][0]['to'] = str(self.home / 'secret')
        mf.write_text(json.dumps(data), encoding='utf-8')
        self.assertIn('nằm ngoài', ' '.join(sd.restore(backup)['problems']))


class Visibility(Home):
    # Phát hiện 3: Claude và Codex nhìn thấy thư mục khác nhau; cùng đường dẫn không đếm hai lần.
    def test_claude_and_codex_copies_both_kept(self):
        skill(self.home / '.agents/skills', 'pdf-tools', 'Merge and split PDF files')
        p = sd.scan(self.proj, self.home)
        self.assertEqual(self.item(p, 'pdf-tools')['action'], 'keep')
        self.assertEqual(self.item(p, 'pdf-tools', 'codex')['action'], 'keep')
        skill(self.proj / '.agents/skills', 'pdf-tools', 'Merge and split PDF files')
        p = sd.scan(self.proj, self.home)
        self.assertEqual(self.item(p, 'pdf-tools', 'codex', 'project')['action'], 'remove')

    def test_project_equal_to_home_not_counted_twice(self):
        p = sd.scan(self.home, self.home)
        paths = [x['path'] for x in p['items']]
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(self.item(p, 'pdf-tools', scope='project')['action'], 'keep')
        self.assertFalse(any('bản sao y hệt' in x['why'] for x in p['items']))


class VisibilityUnderCodexAncestor(Visibility):
    # 5.6: thư mục tổ tiên tên .codex không được làm skill của Claude thành skill của Codex.
    BASE = '.codex/workspace'

    def test_claude_skill_stays_claude(self):
        p = sd.scan(self.proj, self.home)
        self.assertEqual({x['client'] for x in p['items']}, {'claude'})


class LostInBothPlaces(Home):
    # 5.6: mục 'moving' mất cả ở nguồn lẫn sao lưu phải chặn kết luận khôi phục.
    def test_missing_both_blocks_restore(self):
        p = sd.scan(self.proj, self.home)
        real = shutil.move

        def lose(src, dst):
            shutil.rmtree(src)  # giả lập: tiến trình chết sau khi xóa nguồn, trước khi bản sao lưu được ghi
            raise KeyboardInterrupt
        with mock.patch.object(sd.shutil, 'move', lose), self.assertRaises(KeyboardInterrupt):
            sd.apply(p, only=['aadd'], backup_dir=self.t / 'bk', execute=True)
        backup = next((self.t / 'bk').iterdir())
        prev = sd.restore(backup)
        self.assertFalse(prev['applied'])
        msg = ' '.join(prev['problems'])
        self.assertIn('MẤT ở cả hai nơi', msg)
        self.assertIn(str(self.home / '.claude/skills/aadd'), msg)
        with self.assertRaises(ValueError) as e:
            sd.restore(backup, execute=True)
        self.assertIn(str(self.home / '.claude/skills/aadd'), str(e.exception))


class AcceptanceIds(unittest.TestCase):
    # 5.6: AC1 không được tính là có chỉ vì báo cáo nhắc AC10.
    def test_ac1_ac10(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / 'docs/aadd/stories/S-1'
            d.mkdir(parents=True)
            (d / 'requirements.md').write_text('- AC1: a\n- AC10: b\n', encoding='utf-8')
            (d / 'test-report.md').write_text('AC1 được nhắc ở đây nhưng không có kết quả\n## Kết quả kiểm tra\n- e2e: RED — x\n- e2e: PASS — AC10 ok\n', encoding='utf-8')
            r = gate.story(t, 'S-1')
            self.assertIn('test-report', r['blocked'])
            detail = [c for c in r['checks'] if c['check'] == 'test-report'][0]['detail']
            self.assertIn('AC1', detail)
            self.assertNotIn('AC10', detail.split(':', 1)[1])
            (d / 'test-report.md').write_text('## Kết quả kiểm tra\n- e2e: RED — x\n- e2e: PASS — AC10 ok\n- unit: PASS — AC1 ok\n', encoding='utf-8')
            self.assertNotIn('test-report', gate.story(t, 'S-1')['blocked'])


JUDGE = """# Judge vòng 1
Seat: kỹ sư trực sự cố
Judge: opus | Builder: sonnet

## Suspicions
- S1 a. Proof: `pytest -k a` pass. Result: holds
- S2 b. Proof: `pytest -k b` pass. Result: broken
- S3 c. Proof: src/split.py dòng 3. Result: holds
- S4 d. Proof: `pytest -k d` pass. Result: holds
- S5 e. Proof: `pytest -k e` pass. Result: holds

## Findings
- F1 [major] b hỏng (S2)

## Fixes
- S2 sửa ở a1b2c3d, `pytest -k b` pass

Verdict: fixed
Ready to ship: no
"""


class ReviewStates(unittest.TestCase):
    # 5.6: thiếu Judge/Builder là "chưa xác minh", không phải review độc lập.
    def test_three_states(self):
        from eval import check_judge
        self.assertEqual(check_judge(JUDGE)['review'], 'independent')
        same = JUDGE.replace('Judge: opus', 'Judge: sonnet') + 'Ghi chú: self-review\n'
        self.assertEqual(check_judge(same)['review'], 'self-review')
        bare = JUDGE.replace('Judge: opus | Builder: sonnet\n', '')
        r = check_judge(bare)
        self.assertEqual((r['status'], r['review'], r['self_review']), ('PASS', 'unverified', False))
        self.assertEqual(check_judge(bare, risk='R2')['status'], 'FAIL')
        self.assertEqual(check_judge(same, risk='R2')['status'], 'FAIL')
        self.assertEqual(check_judge(JUDGE, risk='R2')['status'], 'PASS')

    def test_gate_gap_and_r2_block(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / 'docs/aadd/stories/S-1'
            d.mkdir(parents=True)
            (d / 'requirements.md').write_text('- AC1: a\n', encoding='utf-8')
            (d / 'test-report.md').write_text('## Kết quả kiểm tra\n- e2e: RED — x\n- e2e: PASS — AC1 ok\n', encoding='utf-8')
            (d / 'review.md').write_text('APPROVE', encoding='utf-8')
            (d / 'triage.md').write_text('F1 accept. sửa ở a1b2c3d\n', encoding='utf-8')
            (d / 'judge-1.md').write_text(JUDGE.replace('Judge: opus | Builder: sonnet\n', ''), encoding='utf-8')
            r = gate.story(t, 'S-1')
            self.assertIn('review-unverified:judge-1.md', r['gaps'])
            self.assertEqual(r['status'], 'PASS_WITH_GAPS')
            s = Path(t) / 'docs/aadd/sprints/sprint-1'
            s.mkdir(parents=True)
            (s / 'SPRINT.md').write_text('| ID | Story | Điểm | Risk | Trạng thái |\n| S-1 | Thanh toán | 3 | R2 | Review |\n', encoding='utf-8')
            r = gate.story(t, 'S-1')
            self.assertEqual((r['risk'], r['status']), ('R2', 'BLOCKED'))
            self.assertIn('judge:judge-1.md', r['blocked'])
            (d / 'judge-1.md').write_text(JUDGE, encoding='utf-8')
            self.assertNotIn('judge:judge-1.md', gate.story(t, 'S-1')['blocked'])


class GateFormat(unittest.TestCase):
    # Phát hiện 5: dòng sai định dạng không được biến mất khỏi đánh giá.
    def report(self, body):
        return gate.parse_results('## Kết quả kiểm tra\n' + body)

    def test_names_with_spaces_and_unreadable_lines(self):
        h, bad = self.report('- e2e checkout: FAIL — 1 failed\n- unit: PASS — ok\n')
        self.assertEqual((h['e2e checkout'][-1][0], bad), ('FAIL', []))
        h, bad = self.report('- unit: PASS — ok\n- e2e: FAILED (2)\nTất cả ổn\n<!-- ghi chú -->\n')
        self.assertEqual(bad, ['- e2e: FAILED (2)', 'Tất cả ổn'])

    def test_gate_blocks_on_unreadable(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / 'docs/aadd/stories/S-1'
            d.mkdir(parents=True)
            (d / 'requirements.md').write_text('- AC1: a\n', encoding='utf-8')
            (d / 'test-report.md').write_text('AC1\n## Kết quả kiểm tra\n- e2e: RED — x\n- e2e: PASS — y\n- e2e checkout | FAIL\n', encoding='utf-8')
            r = gate.story(t, 'S-1')
            self.assertIn('results-format', r['blocked'])
            self.assertIn('e2e checkout | FAIL', [c for c in r['checks'] if c['check'] == 'results-format'][0]['detail'])


class UpgradeFromReleases(unittest.TestCase):
    # Phát hiện 4: --upgrade phải nhận file gốc của các bản 5.x đã phát hành.
    def test_baseline_lists_releases(self):
        data = json.loads((ROOT / 'baseline-hashes.json').read_text(encoding='utf-8'))
        self.assertTrue({'5.1', '5.2', '5.3', '5.4'} <= set(data['releases']))

    def test_upgrade_restore_cycle_from_zip(self):
        zips = [Path(p) for p in os.environ.get('AADD_OLD_ZIPS', '').split(os.pathsep) if p]
        zips = [z for z in zips if z.is_file()]
        if not zips:
            self.skipTest('đặt AADD_OLD_ZIPS=đường/dẫn/AADD-5.2.zip để chạy chu trình nâng cấp thật')
        import zipfile
        for z in zips:
            for suite in (False, True):
                with tempfile.TemporaryDirectory() as t, self.subTest(zip=z.name, suite=suite):
                    t = Path(t)
                    zipfile.ZipFile(z).extractall(t / 'old')
                    old_src = next((t / 'old').iterdir())
                    proj = t / 'p'
                    proj.mkdir()
                    old_install = {}
                    for origin, dest in install.MAPPING + (install.SUITE if suite else []):
                        base = old_src / origin
                        for f in base.rglob('*') if base.is_dir() else []:
                            if f.is_file():
                                rel = (Path(dest) / f.relative_to(base)).as_posix()
                                (proj / rel).parent.mkdir(parents=True, exist_ok=True)
                                shutil.copyfile(f, proj / rel)
                                old_install[rel] = hashlib.sha256(f.read_bytes()).hexdigest()
                    with contextlib.redirect_stdout(io.StringIO()):
                        backup = install.install(proj, True, True, backup_dir=t / 'bk', suite=suite)
                    for origin, dest in install.MAPPING + (install.SUITE if suite else []):
                        for f in (ROOT / origin).rglob('*'):
                            if f.is_file() and '__pycache__' not in f.parts:
                                rel = (Path(dest) / f.relative_to(ROOT / origin)).as_posix()
                                self.assertEqual((proj / rel).read_bytes(), f.read_bytes(), rel)
                    install.restore(proj, backup)
                    for rel, h in old_install.items():
                        self.assertEqual(hashlib.sha256((proj / rel).read_bytes()).hexdigest(), h, rel)


if __name__ == '__main__':
    unittest.main()
