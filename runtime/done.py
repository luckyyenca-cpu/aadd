"""Chốt chặn trước khi ghi Done: story phải có đủ file bằng chứng, AC quan sát được, không xóa test, và eval.py trả mã 0.
Chỉ kiểm hình thức (file có, eval qua, diff test), không kiểm lại nội dung. Dùng: python done.py <ID> [--root .]; mã 0 = đủ, 4 = thiếu."""
import argparse, json, re, subprocess, sys
from pathlib import Path

FILES = ('requirements.md', 'test-report.md', 'review.md', 'triage.md', 'tu-kiem.md')
AC_LINE = re.compile(r'\bAC[- ]?\d+\b', re.I)
OBSERVABLE = re.compile(r'\b(khi|given|when)\b.*\b(thì|then|phải thấy|sẽ thấy)\b', re.I)
VAGUE = re.compile(r'\b(nhanh|đẹp|mượt|ổn|tốt|hợp lý|dễ dùng|thân thiện)\b', re.I)
TEST_DIRS = ('test', 'tests', 'spec', '__tests__')


def check_ac(text):
    """AC phải có dạng 'Khi … thì …' (hoặc Given/When/Then); từ mơ hồ không kèm số là cảnh báo."""
    acs = [l for l in text.splitlines() if AC_LINE.search(l)]
    if not acs:
        return ['requirements.md không có dòng AC nào (AC-1: Khi <làm gì> thì <thấy gì>)'], []
    miss = [f'AC không quan sát được: {l.strip()[:80]}' for l in acs if not OBSERVABLE.search(l)]
    warn = [f'AC có từ mơ hồ không kèm số đo: {l.strip()[:80]}' for l in acs if VAGUE.search(l) and not re.search(r'\d', AC_LINE.sub('', l))]
    return miss, warn


def check_tests(root, story):
    """Test bị xóa hoặc bớt dòng so với BASELINE phải có lý do trong DECISIONS.md (dòng chứa ID story và 'xóa test')."""
    base = Path(root) / 'docs/aadd/stories' / story / 'BASELINE'
    if not base.is_file():
        return []
    r = subprocess.run(['git', 'diff', '--numstat', base.read_text(encoding='utf-8').split()[0], '--'] + list(TEST_DIRS),
                       cwd=root, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:
        return []  # git không đọc được baseline: gate.py (suite) báo "chưa xác minh độ phủ"
    shrunk = []
    for line in r.stdout.splitlines():
        parts = line.split('\t')
        if len(parts) == 3 and parts[0] != '-' and int(parts[0]) < int(parts[1]):  # added < deleted
            shrunk.append(parts[2])
    if not shrunk:
        return []
    dec = Path(root) / 'docs/aadd/DECISIONS.md'
    ok = dec.is_file() and any(story in l and 'xóa test' in l.lower() for l in dec.read_text(encoding='utf-8').splitlines())
    return [] if ok else [f'test bị bớt so với BASELINE ({", ".join(shrunk)}); cần một dòng trong DECISIONS.md có "{story}" và "xóa test" nêu lý do']


SCHEMA_PATH = re.compile(r'(^|/)(migrations?|schema)(/|\.|$)|\.sql$', re.I)
UPGRADE_LINE = re.compile(r'^\s*-\s*(upgrade[^:]*):\s*(PASS|FAIL|NOT_RUN|WAIVED|RED)\b', re.I)


def check_upgrade(root, story):
    """Story đổi schema/migration so với BASELINE phải có kiểm tra `upgrade` cuối cùng là PASS trong test-report.md:
    dữ liệu mẫu của bản trước, chạy migration, mở được ở bản mới và đúng số bản ghi."""
    d = Path(root) / 'docs/aadd/stories' / story
    base = d / 'BASELINE'
    if not base.is_file():
        return []
    run = lambda *a: subprocess.run(['git', *a], cwd=root, capture_output=True, text=True, encoding='utf-8', errors='replace')
    diff = run('diff', '--name-only', base.read_text(encoding='utf-8').split()[0])
    if diff.returncode:
        return []  # git không đọc được baseline: gate.py (suite) báo "chưa xác minh"
    names = diff.stdout.splitlines() + run('ls-files', '--others', '--exclude-standard').stdout.splitlines()
    touched = sorted({n for n in names if SCHEMA_PATH.search(n) and not n.startswith('docs/aadd/')})
    if not touched:
        return []
    rep = d / 'test-report.md'
    last = None
    for line in (rep.read_text(encoding='utf-8').splitlines() if rep.is_file() else []):
        m = UPGRADE_LINE.match(line)
        if m:
            last = m.group(2).upper()
    if last == 'PASS':
        return []
    return [f'story đổi schema/migration ({", ".join(touched[:5])}) nhưng test-report.md chưa có dòng '
            f'"- upgrade ...: PASS" (dữ liệu mẫu bản trước → migration → mở được ở bản mới); kết quả cuối: {last or "không có"}']


def warnings(root, story):
    """Cảnh báo không chặn Done (AC có từ mơ hồ)."""
    req = Path(root) / 'docs' / 'aadd' / 'stories' / story / 'requirements.md'
    return check_ac(req.read_text(encoding='utf-8'))[1] if req.is_file() else []


def gate(root, story):
    """Danh sách điều còn thiếu (rỗng = được ghi Done)."""
    d = Path(root) / 'docs' / 'aadd' / 'stories' / story
    miss = [f for f in FILES if not (d / f).is_file()]
    if (d / 'requirements.md').is_file():
        miss += check_ac((d / 'requirements.md').read_text(encoding='utf-8'))[0]
    miss += check_tests(root, story)
    miss += check_upgrade(root, story)
    judges = sorted(d.glob('judge-*.md')) or sorted(d.glob('judge.md'))
    if not judges:
        return miss + ['judge-<vòng>.md (kết quả của agent judge, model khác coder)']
    ev = str(Path(__file__).with_name('eval.py'))
    runs = [('eval.py judge', [ev, 'judge', str(judges[-1])])]
    if (d / 'triage.md').is_file():
        runs.append(('eval.py triage', [ev, 'triage', str(judges[-1]), str(d / 'triage.md')]))
    for name, cmd in runs:
        r = subprocess.run([sys.executable, '-X', 'utf8'] + cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode:
            miss.append(f'{name} chưa qua: {(r.stdout + r.stderr).strip()[:300]}')
    return miss


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('story'); ap.add_argument('--root', default='.')
    a = ap.parse_args()
    if a.story == 'selftest':
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            miss = gate(t, 'S1')
            assert 'review.md' in miss and 'tu-kiem.md' in miss
        assert check_ac('AC-1: Khi bấm Lưu thì thấy thông báo')[0] == []
        assert check_ac('AC-1: Trang chạy nhanh')[0] and check_ac('AC-1: Khi mở thì thấy trang nhanh')[1]
        print('selftest OK'); sys.exit(0)
    miss = gate(a.root, a.story)
    print(json.dumps({'story': a.story, 'done_ok': not miss, 'thieu': miss, 'canh_bao': warnings(a.root, a.story)}, ensure_ascii=False, indent=1))
    sys.exit(4 if miss else 0)
