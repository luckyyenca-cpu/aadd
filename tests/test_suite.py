import contextlib
import datetime
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'runtime'), str(ROOT / 'suite/runtime')]
import gate
import install
import ledger
import modelcheck
import overnight
import report

PY = sys.executable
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


def git(root, *args):
    subprocess.run(['git', '-c', 'user.name=T', '-c', 'user.email=t@example.invalid', *args], cwd=root,
                   check=True, capture_output=True)


class Project(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root = self.tmp / 'proj'
        (self.root / 'src').mkdir(parents=True)
        (self.root / 'tests').mkdir()
        (self.root / 'src/split.py').write_text(encoding='utf-8', data='def split(t, n):\n    b, r = divmod(t, n)\n    return [b + (i < r) for i in range(n)]\n')
        (self.root / 'tests/check_split.py').write_text(encoding='utf-8', data=
            'import sys\nsys.path.insert(0, "src")\nfrom split import split\n'
            'assert all(sum(split(t, n)) == t for t in range(50) for n in range(1, 7))\n')
        git(self.root, 'init', '-q')
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-qm', 'init')
        self.argv = [PY, 'tests/check_split.py']

    def broken_copy(self):
        copy = self.tmp / 'red'
        shutil.copytree(self.root, copy, ignore=shutil.ignore_patterns('.git', 'docs'))
        (copy / 'src/split.py').write_text(encoding='utf-8', data='def split(t, n):\n    return [t // n] * n\n')
        return copy


class Ledger(Project):
    def test_lifecycle(self):
        ledger.add(self.root, 'INV-cents', 'invariant', 'sampled', ['src/split.py'], self.argv)
        self.assertEqual(ledger.status(self.root)[0]['problems'], ['never-run', 'never-red'])
        with self.assertRaises(ValueError):
            ledger.red(self.root, 'INV-cents', self.root)
        same = self.tmp / 'same'
        shutil.copytree(self.root, same, ignore=shutil.ignore_patterns('.git'))
        with self.assertRaisesRegex(ValueError, 'chưa cài lỗi'):
            ledger.red(self.root, 'INV-cents', same)
        self.assertTrue(ledger.red(self.root, 'INV-cents', self.broken_copy())['red'])
        self.assertEqual(ledger.run(self.root)[0]['status'], 'pass')
        self.assertTrue(ledger.status(self.root)[0]['ok'])
        self.assertEqual(ledger.cover(self.root, 'src/split.py')['status'], 'COVERED')
        self.assertEqual(ledger.cover(self.root, 'src/other.py')['status'], 'NO RULE')
        (self.root / 'src/split.py').write_text(encoding='utf-8', data='def split(t, n):\n    return [t]\n')
        self.assertIn('stale', ledger.status(self.root)[0]['problems'])

    def test_check_that_never_fails_is_rejected(self):
        ledger.add(self.root, 'WEAK', 'invariant', 'sampled', ['src/split.py'], [PY, '-c', 'pass'])
        self.assertFalse(ledger.red(self.root, 'WEAK', self.broken_copy())['red'])
        self.assertIn('never-red', ledger.status(self.root)[0]['problems'])

    def test_waive_and_validation(self):
        with self.assertRaises(ValueError):
            ledger.waive(self.root, 'W1', ['src/split.py'], 'ngắn')
        ledger.waive(self.root, 'W1', ['src/split.py'], 'chỉ là nội dung chữ, không có logic')
        self.assertTrue(ledger.status(self.root)[0]['ok'])
        with self.assertRaises(ValueError):
            ledger.add(self.root, 'X', 'invariant', 'sampled', ['src/none.py'], self.argv)
        with self.assertRaises(ValueError):
            ledger.add(self.root, 'Y', 'invariant', 'sampled', ['src/split.py'], 'pytest')


class ModelCheck(unittest.TestCase):
    def spec(self):
        return modelcheck.load_spec(ROOT / 'suite/runtime/examples/spec_example.py')

    def test_example_exhaustive(self):
        m = self.spec()
        r = modelcheck.explore(m.INIT, m.ACTIONS, m.INVARIANTS)
        self.assertEqual((r['status'], r['level']), ('PASS', 'exhaustive'))
        self.assertGreater(r['states'], 300)

    def test_bug_gives_shortest_trace(self):
        m = self.spec()
        actions = dict(m.ACTIONS)
        actions['compute'] = lambda s: [] if s[2] is not None else [(s[0], s[1], tuple([s[0] // s[1]] * s[1]))]
        r = modelcheck.explore(m.INIT, actions, m.INVARIANTS)
        self.assertEqual(r['status'], 'FAIL')
        self.assertEqual(r['violation']['property'], 'giữ-đủ-từng-đồng')
        self.assertLessEqual(len(r['violation']['steps']), 3)

    def test_bounded_and_liveness(self):
        m = self.spec()
        self.assertEqual(modelcheck.explore(m.INIT, m.ACTIONS, m.INVARIANTS, max_states=10)['level'], 'bounded')
        r = modelcheck.explore([0], {'inc': lambda s: [s + 1] if s < 3 else []}, {}, goal=lambda s: s == 5)
        self.assertEqual((r['status'], r['violation']['kind']), ('FAIL', 'liveness'))


REPORT = """Bảng AC → kiểm tra nằm trong từng dòng kết quả.

## Kết quả kiểm tra
- e2e: RED — cài lỗi vào bản sao, `pytest` fail
- e2e: PASS — AC1, `pytest` 12 passed
- unit: PASS — AC2, `pytest -k unit` 30 passed
"""


class Gate(Project):
    def write_story(self, judge=JUDGE, triage='F1 accept. sửa ở a1b2c3d\n', review='Kết luận: APPROVE', report=REPORT):
        d = self.root / 'docs/aadd/stories/S-1'
        d.mkdir(parents=True, exist_ok=True)
        (d / 'requirements.md').write_text(encoding='utf-8', data='- AC1: a\n- AC2: b\n')
        (d / 'test-report.md').write_text(encoding='utf-8', data=report)
        (d / 'review.md').write_text(encoding='utf-8', data=review)
        (d / 'judge-1.md').write_text(encoding='utf-8', data=judge)
        (d / 'triage.md').write_text(encoding='utf-8', data=triage)
        return d

    def head(self):
        return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=self.root).decode().strip()

    def cover_all(self):
        ledger.waive(self.root, 'W1', ['src/split.py'], 'chỉ thử nghiệm cho test này')

    def test_pass_needs_coverage(self):
        self.write_story()
        r = gate.story(self.root, 'S-1')
        self.assertEqual(r['status'], 'PASS_WITH_GAPS', r['checks'])
        self.assertEqual(r['gaps'], ['coverage'])
        self.assertIn('chưa xác minh độ phủ', [c for c in r['checks'] if c['check'] == 'coverage'][0]['detail'])
        self.assertFalse(r['release_authorized'])
        self.cover_all()
        base = self.head()
        (self.root / 'src/split.py').write_text(encoding='utf-8', data='def split(t, n):\n    return [t]\n')
        r = gate.story(self.root, 'S-1', base)
        self.assertNotIn('coverage', r['gaps'] + r['blocked'], r['checks'])

    def test_later_pass_line_does_not_hide_failure(self):
        # Phát hiện 1: dòng "Kết quả: PASS" không được che FAIL/NOT_RUN.
        bad = REPORT + '- api: FAIL — 2 failed\n- ui: NOT_RUN — chưa chạy\nKết quả: PASS\n'
        self.write_story(report=bad)
        r = gate.story(self.root, 'S-1')
        self.assertTrue({'result:api', 'result:ui'} <= set(r['blocked']), r['blocked'])
        self.assertIn('results-format', r['blocked'])  # dòng tổng trong mục kết quả là dòng sai định dạng
        fixed = bad.replace('Kết quả: PASS\n', '') + '- api: PASS — sửa ở a1b2c3d\n- ui: PASS — chạy lại\n'
        self.write_story(report=fixed)
        self.assertEqual(gate.story(self.root, 'S-1')['blocked'], [])

    def test_red_is_not_pass(self):
        self.write_story(report='AC1 AC2\n## Kết quả kiểm tra\n- e2e: RED — lỗi cài sẵn\n')
        r = gate.story(self.root, 'S-1')
        self.assertTrue({'result:e2e', 'red-run'} <= set(r['blocked']))
        self.write_story(report='AC1 AC2\n## Kết quả kiểm tra\n- e2e: PASS — ok\n')
        self.assertIn('red-run', gate.story(self.root, 'S-1')['blocked'])
        self.write_story(report='AC1 AC2\nKết quả: PASS\n')
        self.assertIn('results', gate.story(self.root, 'S-1')['blocked'])

    def test_waived_is_gap_not_pass(self):
        self.write_story(report=REPORT + '- perf: WAIVED — không có máy đo, người dùng chấp nhận\n')
        r = gate.story(self.root, 'S-1')
        self.assertEqual(r['status'], 'PASS_WITH_GAPS')
        self.assertIn('result:perf', r['gaps'])
        self.write_story(report=REPORT + '- perf: WAIVED\n')
        self.assertIn('result:perf', gate.story(self.root, 'S-1')['blocked'])

    def test_blocks(self):
        self.write_story(triage='')
        self.assertIn('triage', gate.story(self.root, 'S-1')['blocked'])
        self.write_story(review='CẦN SỬA')
        self.assertIn('review', gate.story(self.root, 'S-1')['blocked'])
        self.write_story(report=REPORT.replace('AC2, ', ''))
        self.assertIn('test-report', gate.story(self.root, 'S-1')['blocked'])

    def test_ui_not_run_is_gap_and_errors_block(self):
        d = self.write_story()
        (d / 'ui.md').write_text(encoding='utf-8', data='màn hình')
        self.assertIn('ui-check', gate.story(self.root, 'S-1')['blocked'])
        (d / 'ui-check.json').write_text(encoding='utf-8', data='{"status":"NOT_RUN","reason":"chưa có playwright"}')
        r = gate.story(self.root, 'S-1')
        self.assertEqual(r['status'], 'PASS_WITH_GAPS')
        self.assertIn('ui-check', r['gaps'])
        (d / 'ui-check.json').write_text(encoding='utf-8', data=json.dumps({'status': 'PASS', 'elements': 9, 'broken': 0, 'details': [
            {'url': '/', 'viewport': 'mobile', 'status': 'ok'}, {'url': '/', 'viewport': 'desktop', 'status': 'error', 'reasons': ['đo thất bại']}]}))
        self.assertIn('ui-check', gate.story(self.root, 'S-1')['blocked'])

    def test_ledger_cover_uses_baseline_file(self):
        # Phát hiện 2: baseline lưu theo story, không cần --base.
        d = self.write_story()
        self.cover_all()
        (d / 'BASELINE').write_text(encoding='utf-8', data=self.head() + '\n')
        (self.root / 'src/new.py').write_text(encoding='utf-8', data='x = 1\n')
        (self.root / 'tests/test_new.py').write_text(encoding='utf-8', data='x = 1\n')
        r = gate.story(self.root, 'S-1')
        self.assertIn('coverage', r['blocked'])
        detail = [c for c in r['checks'] if c['check'] == 'coverage'][0]['detail']
        self.assertIn('src/new.py', detail)
        self.assertNotIn('tests/test_new.py', detail)
        (d / 'BASELINE').write_text(encoding='utf-8', data='khong-co-commit-nay\n')
        self.assertIn('coverage', gate.story(self.root, 'S-1')['gaps'])

    def test_exit_codes(self):
        self.write_story()
        out = subprocess.run([PY, str(ROOT / 'suite/runtime/gate.py'), '--root', str(self.root), 'story', 'S-1'], capture_output=True, encoding='utf-8')
        self.assertEqual(out.returncode, 3, out.stderr)

    def test_report_html(self):
        self.write_story()
        s = self.root / 'docs/aadd/sprints/sprint-1'
        s.mkdir(parents=True)
        (s / 'SPRINT.md').write_text(encoding='utf-8', data='# Sprint 1\nMục tiêu sprint: chia hóa đơn <đúng>\n| ID | Story | Điểm | Risk | Trạng thái | Ghi chú |\n| S-1 | Chia | 3 | R1 | Done | coder:sonnet |\n')
        out = report.build(self.root, '1')
        text = Path(out['report']).read_text(encoding='utf-8')
        self.assertEqual((out['stories'], out['pass'], out['gaps']), (1, 0, 1))
        self.assertIn('&lt;đúng&gt;', text)
        self.assertIn('prefers-color-scheme', text)


class Overnight(Project):
    def test_scope_and_time(self):
        with self.assertRaises(ValueError):
            overnight.start(self.root, 13, ['S-1'], ['src/'])
        overnight.start(self.root, 2, ['S-1'], ['src/'])
        with self.assertRaises(ValueError):
            overnight.start(self.root, 2, ['S-1'], ['src/'])
        (self.root / 'src/split.py').write_text(encoding='utf-8', data='# sửa\n')
        (self.root / 'docs/aadd/DECISIONS.md').write_text(encoding='utf-8', data='| a |\n')
        self.assertEqual(overnight.check(self.root)['decision'], 'CONTINUE')
        (self.root / 'README.md').write_text(encoding='utf-8', data='ngoài phạm vi')
        r = overnight.check(self.root)
        self.assertEqual(r['decision'], 'STOP')
        self.assertIn('README.md', ' '.join(r['reasons']))
        self.assertEqual(overnight.check(self.root)['decision'], 'STOP')

    def test_expired(self):
        overnight.start(self.root, 1, ['S-1'], ['src/'])
        p = self.root / overnight.STATE
        data = json.loads(p.read_text(encoding='utf-8'))
        data['ends'] = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=1)).isoformat()
        p.write_text(encoding='utf-8', data=json.dumps(data))
        self.assertIn('hết giờ', ' '.join(overnight.check(self.root)['reasons']))


    def test_single_file_scope_is_exact(self):
        # Phát hiện 3: phạm vi một file không được cho phép file cùng tiền tố.
        (self.root / 'src/sub').mkdir()
        overnight.start(self.root, 2, ['S-1'], ['src/split.py', 'src/sub'])
        (self.root / 'src/split.py').write_text(encoding='utf-8', data='# sửa\n')
        (self.root / 'src/sub/a.py').write_text(encoding='utf-8', data='x = 1\n')
        self.assertEqual(overnight.check(self.root)['decision'], 'CONTINUE')
        (self.root / 'src/split.py.bak').write_text(encoding='utf-8', data='bản sao')
        (self.root / 'src/subway.py').write_text(encoding='utf-8', data='x')
        r = overnight.check(self.root)
        self.assertEqual(r['decision'], 'STOP')
        self.assertIn('src/split.py.bak', ' '.join(r['reasons']))
        self.assertIn('src/subway.py', ' '.join(r['reasons']))

    def test_scope_validation(self):
        for bad in ('../x', '/etc', '.', 'src/../..'):
            with self.assertRaises(ValueError, msg=bad):
                overnight.start(self.root, 1, ['S-1'], [bad])

    def test_fix_rounds_counted(self):
        # Phát hiện 3: max_fix phải được đếm và chặn trước khi làm tiếp.
        overnight.start(self.root, 2, ['S-1', 'S-2'], ['src/'], max_fix=2)
        self.assertTrue(overnight.fix(self.root, 'S-1')['may_continue'])
        self.assertFalse(overnight.fix(self.root, 'S-1')['may_continue'])
        r = overnight.check(self.root)
        self.assertEqual((r['decision'], r['stories'], r['blocked_stories']), ('CONTINUE', ['S-2'], ['S-1']))
        d = self.root / 'docs/aadd/stories/S-2'
        d.mkdir(parents=True)
        (d / 'review.md').write_text(encoding='utf-8', data='Vòng 1: CẦN SỬA\nVòng 2: CẦN SỬA\n')
        r = overnight.check(self.root)
        self.assertEqual(r['decision'], 'STOP')
        self.assertIn('hết 2 vòng sửa', ' '.join(r['reasons']))
        with self.assertRaises(ValueError):
            overnight.fix(self.root, 'S-9')


class SuiteInstall(unittest.TestCase):
    def test_optional(self):
        with tempfile.TemporaryDirectory() as t:
            a, b = Path(t) / 'a', Path(t) / 'b'
            a.mkdir()
            b.mkdir()
            with contextlib.redirect_stdout(io.StringIO()):
                install.install(a, True, backup_dir=Path(t) / 'bk')
                install.install(b, True, backup_dir=Path(t) / 'bk', suite=True)
            self.assertFalse((a / '.aadd/suite').exists())
            self.assertTrue((b / '.aadd/suite/gate.py').is_file())
            self.assertTrue((b / '.claude/skills/aadd-verify/SKILL.md').is_file())
            out = subprocess.run([PY, '-I', str(b / '.aadd/suite/gate.py'), '--root', str(b), 'story', 'S-9'],
                                 capture_output=True, encoding='utf-8')
            self.assertEqual(out.returncode, 1)
            self.assertEqual(json.loads(out.stdout)['status'], 'BLOCKED')


class UiCheck(unittest.TestCase):
    def test_not_run_without_url(self):
        if not shutil.which('node'):
            self.skipTest('không có node')
        with tempfile.TemporaryDirectory() as t:
            r = subprocess.run(['node', str(ROOT / 'suite/runtime/ui_check.mjs'), '--out', t], capture_output=True, encoding='utf-8')
            self.assertEqual(r.returncode, 2)
            self.assertEqual(json.loads((Path(t) / 'ui-check.json').read_text(encoding='utf-8'))['status'], 'NOT_RUN')

    def test_unreachable_page_is_error_not_empty(self):
        # Phát hiện 4: lỗi đo hoặc chụp ảnh phải thành status 'error', không thành kết quả rỗng.
        node, pw = shutil.which('node'), None
        if node:
            groot = subprocess.run(['npm', 'root', '-g'], capture_output=True, encoding='utf-8').stdout.strip()
            pw = Path(groot) / 'playwright' if groot else None
        if not node or not pw or not pw.is_dir():
            self.skipTest('không có node hoặc playwright')
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / 'node_modules').mkdir()
            (t / 'node_modules/playwright').symlink_to(pw)
            shutil.copy(ROOT / 'suite/runtime/ui_check.mjs', t)
            r = subprocess.run(['node', 'ui_check.mjs', '--url', 'http://127.0.0.1:9/', '--out', 'o'], cwd=t, capture_output=True, encoding='utf-8')
            if 'NOT_RUN' in r.stdout:
                self.skipTest('playwright không khởi động được')
            data = json.loads((t / 'o/ui-check.json').read_text(encoding='utf-8'))
            self.assertEqual((r.returncode, data['status']), (1, 'FAIL'))
            self.assertTrue(all(d['status'] == 'error' and d['reasons'] for d in data['details']))


class Encoding(unittest.TestCase):
    def test_text_io_names_encoding(self):
        # Phát hiện 6: Windows mặc định cp1258; mọi read_text/write_text/open văn bản phải ghi encoding.
        import re
        files = [ROOT / 'install.py'] + [f for d in ('runtime', 'suite', 'tests', 'benchmarks', 'tools') for f in (ROOT / d).rglob('*.py')]
        bad = []
        for f in files:
            for n, line in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
                for m in re.finditer(r'\.(read_text|write_text)\(([^()]*(\([^()]*\))?[^()]*)\)', line):
                    if 'encoding' not in m.group(2):
                        bad.append('%s:%d' % (f.relative_to(ROOT), n))
        self.assertEqual(bad, [])


if __name__ == '__main__':
    unittest.main()
