"""Kiểm file tự đánh giá (judge/challenge) và triage. Chỉ đọc file, không chạy lệnh.

Kiểm hình thức của bằng chứng, không kiểm lại bằng chứng đó có đúng không.
Người duyệt vẫn phải đọc file. Xem core/EVAL.md cho mẫu và quy tắc.
"""
import argparse
import json
import re
from pathlib import Path

SEVERITIES = ('blocker', 'major', 'minor', 'nit')
TOKEN = re.compile(r'`[^`]+`|\b[0-9a-f]{7,40}\b|[\w.-]+/[\w./-]+|\b[\w-]+\.(?:py|js|mjs|ts|tsx|jsx|go|rs|java|kt|rb|php|cs|md|json|ya?ml|toml|txt|png|jpg|html|css|sql|sh)\b')
ITEM = re.compile(r'^\s*-\s*([SR]\d+)\b(.*)$')
FINDING = re.compile(r'^\s*-\s*(?:(F\d+)\s*)?\[?(blocker|major|minor|nit)\]?\b(.*)$', re.I)
FINDING_ID = re.compile(r'^\s*-\s*(F\d+)\b', re.I)


def sections(text):
    out, name = {'': []}, ''
    for line in text.splitlines():
        m = re.match(r'^##\s+(.+?)\s*$', line)
        if m:
            name = m.group(1).strip().lower()
            out.setdefault(name, [])
        else:
            out[name].append(line)
    return out


def section(secs, *names):
    for key, lines in secs.items():
        if any(key.startswith(n) for n in names):
            return lines
    return []


def seat_lines(lines):
    return [l.split(':', 1)[1].strip() for l in lines if re.match(r'^\s*Seat\s*:', l, re.I)]


def field(text, name):
    m = re.search(r'^\s*%s\s*:\s*(.+?)\s*$' % name, text, re.I | re.M)
    return m.group(1).strip() if m else None


def parse_items(lines, errors, where):
    items = {}
    for line in lines:
        m = ITEM.match(line)
        if not m:
            continue
        ident, body = m.group(1), m.group(2)
        proof = re.search(r'Proof\s*:(.*?)(?:Result\s*:|$)', body, re.I)
        result = re.search(r'Result\s*:\s*(holds|broken)\b', body, re.I)
        if ident in items:
            errors.append('%s: %s bị lặp' % (where, ident))
        if not proof or not TOKEN.search(proof.group(1)):
            errors.append('%s: %s thiếu Proof chỉ tới lệnh (`...`), file hoặc commit' % (where, ident))
        if not result:
            errors.append('%s: %s thiếu "Result: holds" hoặc "Result: broken"' % (where, ident))
        items[ident] = (result.group(1).lower() if result else None)
    return items


REVIEW_STATES = ('independent', 'self-review', 'unverified')


def check_judge(text, min_items=5, builder=None, judge=None, risk=None):
    """review: 'independent' (Judge và Builder đều ghi và khác nhau), 'self-review' (trùng), 'unverified' (thiếu một trong hai).
    risk='R2': chỉ PASS khi independent."""
    errors, warnings = [], []
    secs = sections(text)
    seats = seat_lines(secs[''] + section(secs, 'suspicions', 'nghi vấn'))
    if not seats:
        errors.append('thiếu dòng "Seat:" (vai người đánh giá) ở đầu file')
    items = parse_items(section(secs, 'suspicions', 'nghi vấn'), errors, 'Suspicions')
    if len(items) < min_items:
        errors.append('cần ít nhất %d nghi vấn S1..Sn, mới có %d' % (min_items, len(items)))
    recheck_lines = section(secs, 'recheck', 'kiểm lại')
    recheck = parse_items(recheck_lines, errors, 'Recheck')
    items.update(recheck)
    findings = {}
    for line in section(secs, 'findings', 'phát hiện'):
        m = FINDING.match(line)
        if m:
            findings[m.group(1) or 'F%d' % (len(findings) + 1)] = (m.group(2).lower(), m.group(3))
        elif FINDING_ID.match(line):
            errors.append('phát hiện thiếu mức độ (blocker/major/minor/nit): %s' % line.strip())
    fixes = section(secs, 'fixes', 'sửa')
    fixed = set()
    for line in fixes:
        m = re.match(r'^\s*-\s*([SR]\d+)\b(.*)$', line)
        if m:
            if TOKEN.search(m.group(2)):
                fixed.add(m.group(1))
            else:
                errors.append('Fixes: %s phải nêu commit, file hoặc lệnh đã chạy lại' % m.group(1))
    broken = [i for i, r in items.items() if r == 'broken']
    open_ids = []
    for ident in broken:
        if ident in fixed:
            continue
        if any(re.search(r'\b%s\b' % ident, f[1]) for f in findings.values()):
            open_ids.append(ident)
        else:
            errors.append('%s broken nhưng không có trong Fixes hay Findings' % ident)
    verdict = (field(text, 'Verdict') or '').lower()
    if verdict not in ('holds', 'fixed', 'needs-work'):
        errors.append('thiếu "Verdict: holds | fixed | needs-work"')
    open_serious = [k for k, (sev, _) in findings.items() if sev in ('blocker', 'major')]
    if open_ids and verdict != 'needs-work':
        errors.append('còn nghi vấn broken chưa sửa (%s): Verdict phải là needs-work' % ', '.join(open_ids))
    if verdict == 'holds':
        if broken:
            errors.append('Verdict holds nhưng có nghi vấn broken: dùng fixed')
        if len(recheck) < 3:
            errors.append('không tìm ra lỗi nào là đáng ngờ: cần "## Recheck" với Seat khác và ít nhất 3 mục R1..Rn')
        recheck_seats = seat_lines(recheck_lines)
        if not recheck_seats or (seats and recheck_seats[0] == seats[0]):
            errors.append('Recheck phải có dòng Seat: khác Seat đầu tiên')
    if verdict == 'fixed' and not broken:
        errors.append('Verdict fixed nhưng không có nghi vấn broken nào')
    ship = (field(text, 'Ready to ship') or '').lower()
    if ship.startswith('yes'):
        if open_ids or verdict == 'needs-work':
            errors.append('"Ready to ship: yes" trong khi còn lỗi mở')
        if not re.search(r'^\s*(Would not ship because|Không ship vì)\s*:', text, re.I | re.M):
            errors.append('"Ready to ship: yes" cần dòng "Không ship vì:" ghi lý do mạnh nhất đã thử và vì sao không đứng vững')
    def model_of(name):
        for line in text.splitlines():
            if line.lstrip().startswith('#'):
                continue
            m = re.search(r'\b%s\s*:\s*([\w.-]+)' % name, line, re.I)
            if m:
                return m.group(1)
        return None
    builder = builder or model_of('Builder')
    judge = judge or model_of('Judge')
    self_review = bool(builder and judge and builder.lower() == judge.lower())
    if not builder or not judge:
        review = 'unverified'
        warnings.append('không xác minh được review độc lập: thiếu %s' % ' và '.join(
            n for n, v in (('"Builder:"', builder), ('"Judge:"', judge)) if not v))
    else:
        review = 'self-review' if self_review else 'independent'
    if self_review and not re.search(r'self-review|tự đánh giá', text, re.I):
        errors.append('judge trùng model với builder: phải ghi rõ "self-review" trong file')
    if (risk or '').upper() == 'R2' and review != 'independent':
        errors.append('story R2 cần judge độc lập đã xác minh (ghi "Judge: <model> | Builder: <model>" khác nhau); hiện là %s' % review)
    if open_serious and verdict != 'needs-work':
        warnings.append('còn phát hiện blocker/major (%s): kiểm triage trước khi Done' % ', '.join(open_serious))
    return {'status': 'FAIL' if errors else 'PASS', 'errors': errors, 'warnings': warnings,
            'suspicions': len(items), 'broken': len(broken), 'findings': sorted(findings),
            'verdict': verdict or None, 'self_review': self_review, 'review': review}


def check_triage(findings_text, triage_text):
    errors, warnings = [], []
    severities = {}
    for line in findings_text.splitlines():
        m = FINDING.match(line)
        if m and m.group(1):
            severities[m.group(1).upper()] = m.group(2).lower()
    decisions = {}
    for line in triage_text.splitlines():
        m = re.match(r'^\s*-?\s*(F\d+)\s+(accept|reject|defer)\.?\s*(.*)$', line, re.I)
        if not m:
            continue
        ident, action, reason = m.group(1).upper(), m.group(2).lower(), m.group(3)
        decisions[ident] = action
        if not TOKEN.search(reason) and not re.search(r'\d', reason):
            errors.append('%s: lý do phải chỉ tới thứ kiểm được (commit, file, `lệnh`, con số)' % ident)
        if action == 'defer' and severities.get(ident) == 'blocker':
            errors.append('%s là blocker, không được defer' % ident)
    for ident in severities:
        if ident not in decisions:
            errors.append('%s chưa có dòng triage' % ident)
    rejected = sum(1 for a in decisions.values() if a == 'reject')
    if decisions and rejected * 2 > len(decisions):
        warnings.append('từ chối %d/%d phát hiện: đọc lại, lỗi hay gặp là tự bảo vệ code của mình' % (rejected, len(decisions)))
    return {'status': 'FAIL' if errors else 'PASS', 'errors': errors, 'warnings': warnings,
            'decisions': decisions}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    j = sub.add_parser('judge', help='kiểm file judge.md hoặc challenge-*.md')
    j.add_argument('file')
    j.add_argument('--min', type=int, default=5)
    j.add_argument('--builder')
    j.add_argument('--judge')
    j.add_argument('--risk', help='R2: bắt buộc review độc lập đã xác minh')
    t = sub.add_parser('triage', help='kiểm triage.md với file phát hiện')
    t.add_argument('findings')
    t.add_argument('triage')
    a = p.parse_args()
    if a.cmd == 'judge':
        out = check_judge(Path(a.file).read_text(encoding='utf-8'), a.min, a.builder, a.judge, a.risk)
    else:
        out = check_triage(Path(a.findings).read_text(encoding='utf-8'), Path(a.triage).read_text(encoding='utf-8'))
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return int(out['status'] != 'PASS')


if __name__ == '__main__':
    import sys as _sys
    for _s in (_sys.stdout, _sys.stderr):
        if hasattr(_s, 'reconfigure'):
            _s.reconfigure(encoding='utf-8')  # console Windows mặc định cp1258
    raise SystemExit(main())
