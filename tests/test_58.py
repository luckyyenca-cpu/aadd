"""5.8: done.py kiểm AC quan sát được và test bị bớt so với BASELINE."""
import pathlib, subprocess, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'runtime'))
import done  # noqa: E402

GIT = ['git', '-c', 'user.name=T', '-c', 'user.email=t@example.test']


def _write(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')


class AC(unittest.TestCase):
    def test_observable(self):
        self.assertEqual(done.check_ac('AC-1: Khi bấm Lưu thì thấy "Đã lưu"')[0], [])
        self.assertEqual(done.check_ac('AC1: Given a cart When checkout Then order id shown')[0], [])
        self.assertTrue(done.check_ac('AC-1: Hệ thống xử lý đúng')[0])
        self.assertTrue(done.check_ac('## Tiêu chí\n- không có mã AC')[0])

    def test_vague_warns_without_number(self):
        self.assertTrue(done.check_ac('AC-1: Khi mở trang thì thấy trang nhanh')[1])
        self.assertEqual(done.check_ac('AC-1: Khi mở trang thì thấy trang trong 2 giây')[1], [])

    def test_gate_blocks_bad_ac(self):
        with tempfile.TemporaryDirectory() as t:
            _write(pathlib.Path(t) / 'docs/aadd/stories/S1/requirements.md', 'AC-1: chạy ổn')
            self.assertTrue(any('quan sát' in m for m in done.gate(t, 'S1')))


class TestShrink(unittest.TestCase):
    def _repo(self, t):
        subprocess.run(['git', 'init', '-q'], cwd=t, check=True)
        _write(pathlib.Path(t) / 'tests/test_a.py', 'def test_a():\n    assert 1\n\ndef test_b():\n    assert 2\n')
        subprocess.run(GIT + ['add', '.'], cwd=t, check=True)
        subprocess.run(GIT + ['commit', '-qm', 'base'], cwd=t, check=True)
        head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=t, capture_output=True, text=True, encoding='utf-8').stdout.strip()
        _write(pathlib.Path(t) / 'docs/aadd/stories/S1/BASELINE', head + '\n')

    def test_deleted_test_blocks_without_decision(self):
        with tempfile.TemporaryDirectory() as t:
            self._repo(t)
            _write(pathlib.Path(t) / 'tests/test_a.py', 'def test_a():\n    assert 1\n')
            self.assertTrue(done.check_tests(t, 'S1'))
            _write(pathlib.Path(t) / 'docs/aadd/DECISIONS.md', '2026-12-04 | test | S1 xóa test test_b vì AC2 bị bỏ | đo được | ok\n')
            self.assertEqual(done.check_tests(t, 'S1'), [])

    def test_growing_tests_pass(self):
        with tempfile.TemporaryDirectory() as t:
            self._repo(t)
            _write(pathlib.Path(t) / 'tests/test_c.py', 'def test_c():\n    assert 3\n')
            self.assertEqual(done.check_tests(t, 'S1'), [])

    def test_no_baseline_skips(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(done.check_tests(t, 'S1'), [])
            self.assertEqual(done.check_upgrade(t, 'S1'), [])


class Upgrade(unittest.TestCase):
    _repo = TestShrink._repo

    def test_schema_change_needs_upgrade_pass(self):
        with tempfile.TemporaryDirectory() as t:
            self._repo(t)
            _write(pathlib.Path(t) / 'migrations/002_add_note.sql', 'ALTER TABLE x ADD note TEXT;\n')
            self.assertTrue(done.check_upgrade(t, 'S1'))  # file mới chưa track vẫn bị thấy
            rep = pathlib.Path(t) / 'docs/aadd/stories/S1/test-report.md'
            _write(rep, '## Kết quả kiểm tra\n- upgrade từ bản 1.0: FAIL — thiếu cột\n')
            self.assertTrue(done.check_upgrade(t, 'S1'))
            _write(rep, '## Kết quả kiểm tra\n- upgrade từ bản 1.0: FAIL — thiếu cột\n- upgrade từ bản 1.0: PASS — 120/120 bản ghi\n')
            self.assertEqual(done.check_upgrade(t, 'S1'), [])

    def test_no_schema_change_no_requirement(self):
        with tempfile.TemporaryDirectory() as t:
            self._repo(t)
            _write(pathlib.Path(t) / 'src/app.py', 'print(1)\n')
            self.assertEqual(done.check_upgrade(t, 'S1'), [])


if __name__ == '__main__':
    unittest.main()
