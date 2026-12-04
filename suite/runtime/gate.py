"""Cổng chất lượng dựa trên bằng chứng cho một story. Chỉ đọc file và git, không chạy test.

python gate.py story S-004 [--base COMMIT]

Kết quả: PASS (mã 0), PASS_WITH_GAPS (mã 3: có mục được miễn hoặc chưa xác minh, liệt kê trong "gaps"; chỉ Done khi người dùng chấp nhận từng mục), BLOCKED (mã 1).
PASS không phải phê duyệt phát hành.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for cand in (HERE.parent / 'runtime', HERE.parents[1] / 'runtime'):
    if (cand / 'eval.py').is_file():
        sys.path.insert(0, str(cand))
        break
sys.path.insert(0, str(HERE))
from eval import check_judge, check_triage  # noqa: E402
import ledger  # noqa: E402

LOGIC = ('.py', '.js', '.mjs', '.ts', '.tsx', '.jsx', '.go', '.rs', '.java', '.kt', '.rb', '.php', '.cs', '.swift', '.sql')


def changed_files(root, base):
    if not base:
        return None
    try:
        out = subprocess.check_output(['git', 'diff', '--name-only', base, '--'], cwd=root, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        return None
    try:
        extra = subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard'], cwd=root, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        extra = b''
    return sorted({x for x in (out + b'\n' + extra).decode().splitlines() if x})


RESULTS = ('PASS', 'FAIL', 'NOT_RUN', 'WAIVED', 'RED')
# Tên kiểm tra có thể có khoảng trắng; trạng thái là từ khóa đầu tiên sau dấu ':' cuối cùng của tên.
RESULT_LINE = re.compile(r'^\s*[-*]\s*`?([^:`]+?)`?\s*:\s*(PASS|FAIL|NOT_RUN|WAIVED|RED)\b\s*(?:[-—–:]\s*)?(.*)$')


def parse_results(text):
    """Đọc mục '## Kết quả kiểm tra' của test-report.md. Dòng sau của cùng một kiểm tra thắng dòng trước.

    Trả về (history, unreadable). Mọi dòng không trống trong mục phải là một dòng kết quả hợp lệ;
    dòng nào không đọc được (kể cả dòng có chữ FAIL sai định dạng) được trả về để cổng chặn PASS.
    """
    m = re.search(r'(?ims)^##\s*Kết quả kiểm tra\s*$(.*?)(?=^##\s|\Z)', text)
    if not m:
        return None, []
    history, unreadable = {}, []
    in_comment = False
    for n, line in enumerate(m.group(1).splitlines(), 1):
        stripped = line.strip()
        if in_comment or stripped.startswith('<!--'):
            in_comment = '-->' not in stripped
            continue
        if not stripped:
            continue
        r = RESULT_LINE.match(line)
        if r:
            history.setdefault(re.sub(r'\s+', ' ', r.group(1).strip()), []).append((r.group(2), r.group(3).strip()))
        else:
            unreadable.append(stripped[:120])
    return history, unreadable


AC_ID = re.compile(r'\bAC\d+\b')


def story_risk(root, ident, risk=None):
    """Risk của story: tham số --risk, hoặc cột R0/R1/R2 trong dòng của story ở SPRINT.md."""
    if risk:
        return risk.upper(), 'tham số --risk'
    for sprint in sorted((Path(root) / 'docs/aadd/sprints').glob('*/SPRINT.md'), reverse=True):
        for line in sprint.read_text(encoding='utf-8').splitlines():
            cells = [c.strip() for c in line.strip().strip('|').split('|')]
            if cells and cells[0] == ident:
                r = next((c for c in cells if re.fullmatch(r'R[012]', c)), None)
                if r:
                    return r, sprint.relative_to(root).as_posix()
    return None, None


def story_baseline(root, ident, base):
    if base:
        return base, 'tham số --base'
    f = Path(root) / 'docs/aadd/stories' / ident / 'BASELINE'
    if f.is_file():
        value = f.read_text(encoding='utf-8').split()
        if value:
            return value[0], 'file BASELINE'
    return None, None


def story(root, ident, base=None, risk=None):
    root = Path(root)
    d = root / 'docs/aadd/stories' / ident
    checks, blocked, gaps = [], [], []

    def check(name, ok, detail, gap=False):
        state = 'ok' if ok and not gap else ('gap' if ok else 'blocked')
        checks.append({'check': name, 'ok': bool(ok), 'state': state, 'detail': detail})
        if not ok:
            blocked.append(name)
        elif gap:
            gaps.append(name)

    req = d / 'requirements.md'
    acs = sorted(set(re.findall(r'\bAC\d+\b', req.read_text(encoding='utf-8')))) if req.is_file() else []
    check('requirements', req.is_file() and acs, '%d AC' % len(acs) if acs else 'thiếu requirements.md hoặc không có AC1..ACn')
    rep = d / 'test-report.md'
    rep_text = rep.read_text(encoding='utf-8') if rep.is_file() else ''
    history, unreadable = parse_results(rep_text)
    # Mỗi AC phải được nêu nguyên mã (AC1 không khớp AC10) trong ít nhất một dòng của mục kết quả.
    linked = {}
    for name, runs in (history or {}).items():
        for ac in set(AC_ID.findall(name + ' ' + ' '.join(d for _, d in runs))):
            linked.setdefault(ac, []).append(name)
    missing = [a for a in acs if a not in linked]
    check('test-report', rep.is_file() and not missing,
          'AC chưa gắn với dòng kết quả nào trong "## Kết quả kiểm tra": %s' % ', '.join(missing) if missing
          else ('mọi AC có kết quả: %s' % '; '.join('%s→%s' % (a, ','.join(sorted(linked[a]))) for a in acs) if rep.is_file() else 'thiếu test-report.md'))
    if unreadable:
        check('results-format', False, '%d dòng trong "## Kết quả kiểm tra" không đọc được (cần "- <tên>: PASS|FAIL|NOT_RUN|WAIVED|RED — chi tiết"): %s'
              % (len(unreadable), ' | '.join(unreadable[:5])))
    if history is None or not history:
        check('results', False, 'test-report.md thiếu mục "## Kết quả kiểm tra" với dòng "- <tên>: PASS|FAIL|NOT_RUN|WAIVED|RED — chi tiết"')
    else:
        for name, runs in sorted(history.items()):
            last, detail = runs[-1]
            if last == 'PASS':
                check('result:' + name, True, 'PASS (lần cuối)' + (' sau RED có chủ đích' if any(r == 'RED' for r, _ in runs) else ''))
            elif last == 'WAIVED':
                check('result:' + name, len(detail) >= 10, 'được miễn: ' + (detail or 'thiếu lý do'), gap=True)
            elif last == 'RED':
                check('result:' + name, False, 'lần cuối là RED: chưa có lần PASS sau khi bỏ lỗi cài sẵn')
            else:
                check('result:' + name, False, '%s (lần cuối)%s' % (last, ': ' + detail if detail else ''))
        reds = [n for n, runs in history.items() if any(r == 'RED' for r, _ in runs[:-1]) and runs[-1][0] == 'PASS']
        check('red-run', reds, 'đỏ rồi xanh: %s' % ', '.join(sorted(reds)) if reds else 'không kiểm tra nào có RED (chủ đích) rồi PASS')
    rev = d / 'review.md'
    rev_text = rev.read_text(encoding='utf-8') if rev.is_file() else ''
    last_verdict = re.findall(r'\b(APPROVE|CẦN SỬA)\b', rev_text)
    check('review', last_verdict and last_verdict[-1] == 'APPROVE', 'kết luận cuối: %s' % (last_verdict[-1] if last_verdict else 'không có'))
    judges = sorted(d.glob('judge-*.md'))
    check('judge-present', judges, '%d vòng judge' % len(judges))
    risk, risk_source = story_risk(root, ident, risk)
    for j in judges:
        r = check_judge(j.read_text(encoding='utf-8'), 8 if 'ship' in j.name else 5, risk=risk)
        check('judge:%s' % j.name, r['status'] == 'PASS', '; '.join(r['errors']) or ('verdict %s, review %s' % (r['verdict'], r['review'])))
        if r['status'] == 'PASS' and r['review'] == 'self-review':
            check('self-review:%s' % j.name, True, 'model chấm trùng model viết code', gap=True)
        elif r['status'] == 'PASS' and r['review'] == 'unverified':
            check('review-unverified:%s' % j.name, True, 'chưa xác minh được judge độc lập: thiếu dòng "Judge: <model> | Builder: <model>"'
                  + ('' if risk else '; chưa biết risk của story (R2 sẽ bị chặn)'), gap=True)
    if judges:
        last = check_judge(judges[-1].read_text(encoding='utf-8'))
        check('judge-final', last['verdict'] in ('holds', 'fixed'), 'vòng cuối: %s' % last['verdict'])
        tri = d / 'triage.md'
        findings = '\n'.join(j.read_text(encoding='utf-8') for j in judges)
        if re.search(r'(?im)^\s*-\s*F\d+', findings):
            r = check_triage(findings, tri.read_text(encoding='utf-8')) if tri.is_file() else {'status': 'FAIL', 'errors': ['thiếu triage.md']}
            check('triage', r['status'] == 'PASS', '; '.join(r['errors']) or 'đủ')
    rows = ledger.status(root)
    base, base_source = story_baseline(root, ident, base)
    if rows:
        bad = [x['id'] + ':' + '/'.join(x['problems']) for x in rows if not x['ok']]
        check('ledger', not bad, ', '.join(bad) or '%d dòng đều ổn' % len(rows))
    files = changed_files(root, base) if base else None
    if not rows:
        check('coverage', True, 'chưa xác minh độ phủ: dự án chưa có verification ledger', gap=True)
    elif not base:
        check('coverage', True, 'chưa xác minh độ phủ: thiếu commit gốc (--base hoặc file BASELINE của story)', gap=True)
    elif files is None:
        check('coverage', True, 'chưa xác minh độ phủ: git không đọc được commit gốc %s' % base, gap=True)
    else:
        covered = {f for x in rows for f in x['files']}
        uncovered = [f for f in files if f.endswith(LOGIC) and f not in covered and not re.search(r'(^|/)tests?/', f)]
        check('coverage', not uncovered, 'NO RULE: %s' % ', '.join(uncovered) if uncovered
              else '%d file đã đổi từ %s (%s), mọi file logic có dòng phủ' % (len(files), base[:12], base_source))
    ui = d / 'ui.md'
    if ui.is_file():
        uic = d / 'ui-check.json'
        if not uic.is_file():
            check('ui-check', False, 'story có giao diện nhưng thiếu ui-check.json (chạy ui_check.mjs hoặc ghi NOT_RUN kèm lý do)')
        else:
            data = json.loads(uic.read_text(encoding='utf-8'))
            status = data.get('status')
            if status == 'NOT_RUN':
                check('ui-check', len(data.get('reason') or '') >= 10, 'giao diện chưa kiểm: ' + (data.get('reason') or 'thiếu lý do'), gap=True)
            else:
                errs = [x for x in data.get('details', []) if x.get('status') != 'ok']
                check('ui-check', status == 'PASS' and not errs and data.get('elements', 0) > 0,
                      '%s, %s lỗi bố cục, %d trang/kích thước không đo được' % (status, data.get('broken'), len(errs)))
    status = 'BLOCKED' if blocked else ('PASS_WITH_GAPS' if gaps else 'PASS')
    return {'story': ident, 'status': status, 'blocked': blocked, 'gaps': gaps, 'checks': checks,
            'baseline': base, 'risk': risk, 'risk_source': risk_source, 'release_authorized': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', default='.')
    sub = p.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('story')
    s.add_argument('id')
    s.add_argument('--base', help='commit gốc của story để tìm file đã đổi')
    s.add_argument('--risk', help='R0/R1/R2; mặc định đọc từ SPRINT.md')
    a = p.parse_args()
    out = story(a.root, a.id, a.base, a.risk)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return {'PASS': 0, 'PASS_WITH_GAPS': 3}.get(out['status'], 1)


if __name__ == '__main__':
    import sys as _sys
    for _s in (_sys.stdout, _sys.stderr):
        if hasattr(_s, 'reconfigure'):
            _s.reconfigure(encoding='utf-8')  # console Windows mặc định cp1258
    raise SystemExit(main())
