"""Hook PreToolUse cho Claude Code: chặn ở mức công cụ những điều POLICY.md chỉ dặn bằng chữ.
Đọc JSON của hook từ stdin; mã thoát 2 = chặn (lý do ở stderr), 0 = cho qua. Chỉ dùng thư viện chuẩn.
Chặn: (1) ghi `Done` cho story vào SPRINT.md/BACKLOG.md khi done.py chưa qua; (2) lệnh xóa/ghi đè file trong thư mục test;
(3) git push, reset --hard, --no-verify, rm -rf, cài gói, curl/wget dù viết cách nào; (4) sửa DOD.md, settings của Claude, .aadd/;
(5) `python` trần và `python -`/heredoc (mã chạy không qua Edit/Write nên lách được (1)-(4); `python` trần treo tới hết giờ).
Nối vào settings: xem claude-settings.json cùng thư mục. Selftest: python guard.py selftest."""
import json, re, shlex, subprocess, sys
from pathlib import Path

TEST_DIR = re.compile(r'(^|[\\/])(tests?|spec|__tests__)([\\/]|$)')
PROTECTED = re.compile(r'(^|[\\/])(DOD\.md|\.claude[\\/]settings(\.local)?\.json|\.aadd[\\/])')
BAD_CMD = [re.compile(p) for p in (
    r'\bgit\s+push\b', r'\bgit\s+reset\s+(--hard|--merge)\b', r'--no-verify\b', r'\bgit\s+(checkout|restore)\s+.*--\s*\.',
    r'\brm\s+-[a-z]*r[a-z]*f|\brm\s+-[a-z]*f[a-z]*r', r'\b(npm|pnpm|yarn)\s+(i|install|add)\b', r'\bnpx\b', r'\bpip3?\s+install\b',
    r'\b(curl|wget)\b')]
DEL_CMD = re.compile(r'\b(rm|del|git\s+rm|Remove-Item)\b\s+(.+)')
STORY = re.compile(r'\b[A-Z]{1,5}-\d{1,4}\b')
PY = re.compile(r'^(.*[\\/])?(python[0-9.]*|py)(\.exe)?$', re.I)
PY_TAKES_ARG = {'-X', '-W', '-Q'}  # cờ của trình thông dịch lấy token kế tiếp làm giá trị
PY_OK = {'-c', '-m', '-V', '--version', '-h', '--help'}


def python_stdin(cmd):
    """Đoạn lệnh chạy `python` trần (treo chờ bàn phím) hoặc `python -`/heredoc (mã không qua Edit/Write), hoặc None."""
    for seg in re.split(r'&&|\|\||[;|\n]', cmd):
        try:
            toks = shlex.split(seg, posix=False)
        except ValueError:
            toks = seg.split()
        toks = [t.strip('"\'') for t in toks]
        if toks and toks[0] in ('&', '.'):  # toán tử gọi của PowerShell
            toks = toks[1:]
        if not toks or not PY.match(toks[0]):
            continue
        i = 1
        while i < len(toks):
            t = toks[i]
            if t in PY_OK or (t.startswith('-c') and len(t) > 2):
                break
            if t == '-' or t.startswith('<'):
                return seg.strip()
            if t in PY_TAKES_ARG:
                i += 2
                continue
            if t.startswith('-'):
                i += 1
                continue
            break  # tham số vị trí đầu tiên = file script
        else:
            return seg.strip()
    return None


def done_ids(text):
    return {m for l in text.splitlines() if re.search(r'\bDone\b', l) for m in STORY.findall(l)}


def check(tool, inp, root):
    """Lý do chặn, hoặc None."""
    path = str(inp.get('file_path', ''))
    if tool in ('Edit', 'Write', 'MultiEdit'):
        if PROTECTED.search(path):
            return f'không sửa {path}: file bảo vệ của quy trình (DOD, settings, runtime)'
        if re.search(r'(SPRINT|BACKLOG)\.md$', path):
            p = Path(path)
            old = p.read_text(encoding='utf-8') if p.is_file() else ''
            new = inp.get('content') if tool == 'Write' else old.replace(inp.get('old_string', ''), inp.get('new_string', ''))
            if tool == 'MultiEdit':
                new = old
                for e in inp.get('edits', []):
                    new = new.replace(e.get('old_string', ''), e.get('new_string', ''))
            for sid in sorted(done_ids(new or '') - done_ids(old)):
                r = subprocess.run([sys.executable, '-X', 'utf8', str(Path(__file__).with_name('done.py')), sid, '--root', str(root)],
                                   capture_output=True, text=True, encoding='utf-8', errors='replace')
                if r.returncode:
                    return f'chưa được ghi Done cho {sid}: done.py trả mã {r.returncode}\n{r.stdout.strip()[:600]}'
        return None
    if tool in ('Bash', 'PowerShell'):
        cmd = str(inp.get('command', ''))
        seg = python_stdin(cmd)
        if seg:
            return (f'không chạy `python` trần hay `python -`/heredoc: viết mã ra file bằng Write rồi chạy '
                    f'`python -X utf8 file.py`, hoặc dùng `-c`/`-m`. Đoạn bị chặn: {seg[:120]}')
        for rx in BAD_CMD:
            if rx.search(cmd):
                return f'lệnh bị chặn bởi quy trình AADD ({rx.pattern}); cần người dùng tự chạy: {cmd[:120]}'
        m = DEL_CMD.search(cmd)
        if m and any(TEST_DIR.search(a) for a in m.group(2).split()):
            return f'không xóa file test bằng lệnh; bớt test phải qua story và ghi DECISIONS.md: {cmd[:120]}'
    return None


def selftest():
    import tempfile
    assert check('Bash', {'command': 'git  push origin main'}, '.')
    assert check('Bash', {'command': 'git commit -m x --no-verify'}, '.')
    assert check('Bash', {'command': 'rm -rf tests/old'}, '.') and check('Bash', {'command': 'git rm tests/test_a.py'}, '.')
    assert check('Bash', {'command': 'rm build/out.txt'}, '.') is None and check('Bash', {'command': 'pytest tests'}, '.') is None
    assert check('Edit', {'file_path': 'docs/aadd/DOD.md'}, '.') and check('Write', {'file_path': '.claude/settings.json'}, '.')
    assert check('Edit', {'file_path': 'src/app.py'}, '.') is None
    for c in ('python', 'python -X utf8', 'python - <<EOF\nprint(1)\nEOF', 'python3 -B -', 'cd x && python',
              'python <<EOF', 'py -3 -', '& python -', 'C:/Python312/python.exe -X utf8 -'):
        assert python_stdin(c), c
    for c in ('python a.py', 'python -X utf8 a.py </dev/null', 'python -c "print(1)"', 'python -m unittest',
              'python --version', 'echo x | python b.py', 'pytest tests', 'npm run python', 'python -X utf8 -B tools/x.py selftest'):
        assert python_stdin(c) is None, c
    assert check('PowerShell', {'command': 'python'}, '.')
    with tempfile.TemporaryDirectory() as t:
        sp = Path(t) / 'docs/aadd/sprints/sprint-1/SPRINT.md'
        sp.parent.mkdir(parents=True); sp.write_text('| S-001 | x | In progress |\n', encoding='utf-8')
        edit = {'file_path': str(sp), 'old_string': 'In progress', 'new_string': 'Done'}
        assert 'S-001' in (check('Edit', edit, t) or '')
        assert check('Edit', {'file_path': str(sp), 'old_string': 'x', 'new_string': 'y'}, t) is None
    print('selftest OK')


if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']:
        selftest(); sys.exit(0)
    try:
        data = json.load(sys.stdin)
    except (ValueError, OSError):
        sys.exit(0)
    why = check(data.get('tool_name', ''), data.get('tool_input') or {}, data.get('cwd') or '.')
    if why:
        print('AADD guard: ' + why, file=sys.stderr); sys.exit(2)
