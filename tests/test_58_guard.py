"""5.8: hook guard.py chặn ghi Done khi done.py chưa qua, xóa test và lệnh nguy hiểm."""
import json, pathlib, subprocess, sys, tempfile, unittest

RUNTIME = pathlib.Path(__file__).resolve().parents[1] / 'runtime'
sys.path.insert(0, str(RUNTIME))
import guard  # noqa: E402


def run_hook(payload):
    return subprocess.run([sys.executable, '-X', 'utf8', str(RUNTIME / 'guard.py')], input=json.dumps(payload),
                          capture_output=True, text=True, encoding='utf-8')


class Guard(unittest.TestCase):
    def test_selftest(self):
        guard.selftest()

    def test_hook_blocks_push_with_exit_2(self):
        r = run_hook({'tool_name': 'Bash', 'tool_input': {'command': 'git push origin HEAD'}, 'cwd': '.'})
        self.assertEqual(r.returncode, 2); self.assertIn('AADD guard', r.stderr)

    def test_hook_passes_plain_command(self):
        r = run_hook({'tool_name': 'Bash', 'tool_input': {'command': 'python -m pytest tests'}, 'cwd': '.'})
        self.assertEqual(r.returncode, 0)

    def test_hook_blocks_python_stdin(self):
        for cmd in ('python - <<EOF\nopen("x","w")\nEOF', 'python'):
            r = run_hook({'tool_name': 'Bash', 'tool_input': {'command': cmd}, 'cwd': '.'})
            self.assertEqual(r.returncode, 2, cmd)
        r = run_hook({'tool_name': 'PowerShell', 'tool_input': {'command': 'python -X utf8 tools/x.py'}, 'cwd': '.'})
        self.assertEqual(r.returncode, 0)

    def test_hook_ignores_bad_stdin(self):
        r = subprocess.run([sys.executable, '-X', 'utf8', str(RUNTIME / 'guard.py')], input='not json', capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0)

    def test_done_blocked_until_done_py_passes(self):
        with tempfile.TemporaryDirectory() as t:
            sp = pathlib.Path(t) / 'docs/aadd/sprints/sprint-1/SPRINT.md'
            sp.parent.mkdir(parents=True); sp.write_text('| S-002 | login | Review |\n', encoding='utf-8')
            r = run_hook({'tool_name': 'Write', 'tool_input': {'file_path': str(sp), 'content': '| S-002 | login | Done |\n'}, 'cwd': t})
            self.assertEqual(r.returncode, 2); self.assertIn('S-002', r.stderr)


if __name__ == '__main__':
    unittest.main()
