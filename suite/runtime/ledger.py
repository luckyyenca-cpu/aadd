"""Verification ledger: mỗi dòng là một thuộc tính đã kiểm, gắn với hash của code nó bao phủ.

File: docs/aadd/verify/ledger.tsv (đi cùng git). Code bao phủ đổi -> dòng thành stale.
Một dòng chỉ được tính khi đã thấy nó đỏ (red) một lần trên lỗi cài sẵn, rồi xanh trên code thật.
Lệnh kiểm chạy không qua shell, chỉ khi có --execute-approved.
"""
import argparse
import csv
import datetime
import hashlib
import json
import subprocess
import sys
from pathlib import Path

LEDGER = Path('docs/aadd/verify/ledger.tsv')
COLUMNS = ['id', 'kind', 'level', 'files', 'files_sha256', 'argv', 'red', 'status', 'last_run', 'note']
KINDS = ('state', 'transition', 'precondition', 'postcondition', 'invariant', 'liveness', 'example', 'waiver')
LEVELS = ('exhaustive', 'bounded', 'sampled', 'waived')


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


def files_digest(root, files):
    h = hashlib.sha256()
    for rel in sorted(files):
        p = Path(root) / rel
        h.update(rel.encode() + b'\0')
        h.update(p.read_bytes() if p.is_file() else b'MISSING')
        h.update(b'\0')
    return h.hexdigest()


def load(root):
    path = Path(root) / LEDGER
    if not path.is_file():
        return []
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def save(root, rows):
    path = Path(root) / LEDGER
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    with tmp.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, COLUMNS, delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def find(rows, ident):
    for r in rows:
        if r['id'] == ident:
            return r
    raise ValueError('Không có dòng %s trong ledger' % ident)


def split_files(value):
    return [x for x in value.split(',') if x]


def add(root, ident, kind, level, files, argv, note=''):
    rows = load(root)
    if any(r['id'] == ident for r in rows):
        raise ValueError('Đã có dòng %s' % ident)
    if kind not in KINDS or level not in LEVELS or kind == 'waiver' or level == 'waived':
        raise ValueError('kind/level không hợp lệ (dùng waive cho miễn trừ)')
    if not files:
        raise ValueError('Cần --files: code mà thuộc tính này bao phủ')
    if not isinstance(argv, list) or not argv or not all(isinstance(x, str) and x for x in argv):
        raise ValueError('--argv phải là mảng JSON các chuỗi, ví dụ ["python","-m","pytest","tests/test_x.py"]')
    for rel in files:
        if not (Path(root) / rel).is_file():
            raise ValueError('Không thấy file %s' % rel)
    rows.append(dict(id=ident, kind=kind, level=level, files=','.join(sorted(files)),
                     files_sha256='', argv=json.dumps(argv), red='', status='never-run', last_run='', note=note))
    save(root, rows)
    return rows[-1]


def waive(root, ident, files, reason):
    if not reason or len(reason.strip()) < 10:
        raise ValueError('Miễn trừ cần lý do cụ thể (>= 10 ký tự)')
    rows = load(root)
    if any(r['id'] == ident for r in rows):
        raise ValueError('Đã có dòng %s' % ident)
    rows.append(dict(id=ident, kind='waiver', level='waived', files=','.join(sorted(files)),
                     files_sha256=files_digest(root, files), argv='', red='n/a', status='waived', last_run=now(), note=reason))
    save(root, rows)
    return rows[-1]


def execute(argv, cwd, timeout):
    try:
        r = subprocess.run(argv, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout, shell=False)
        return r.returncode, (r.stdout + r.stderr)[-4000:].decode('utf-8', 'replace')
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, type(e).__name__


def red(root, ident, copy_dir, timeout=600):
    """Chạy lệnh kiểm trong bản sao tạm đã cài lỗi. Phải thất bại (exit khác 0)."""
    rows = load(root)
    row = find(rows, ident)
    copy_dir = Path(copy_dir).resolve()
    if copy_dir == Path(root).resolve() or copy_dir.is_relative_to(Path(root).resolve()):
        raise ValueError('Bản sao có lỗi phải nằm ngoài dự án')
    if files_digest(copy_dir, split_files(row['files'])) == files_digest(root, split_files(row['files'])):
        raise ValueError('Code bao phủ trong bản sao giống hệt dự án: chưa cài lỗi')
    code, out = execute(json.loads(row['argv']), copy_dir, timeout)
    if code in (0, None):
        row['red'] = 'no'
        save(root, rows)
        return {'id': ident, 'red': False, 'exit_code': code, 'tail': out[-800:],
                'message': 'Lệnh kiểm vẫn xanh (hoặc không chạy được) khi có lỗi: nó không kiểm thuộc tính này'}
    row['red'] = 'yes ' + now()
    save(root, rows)
    return {'id': ident, 'red': True, 'exit_code': code, 'tail': out[-800:]}


def run(root, ident=None, timeout=600):
    rows = load(root)
    results = []
    for row in rows:
        if row['kind'] == 'waiver' or (ident and row['id'] != ident):
            continue
        code, out = execute(json.loads(row['argv']), root, timeout)
        row['status'] = 'pass' if code == 0 else 'fail'
        row['last_run'] = now()
        if code == 0:
            row['files_sha256'] = files_digest(root, split_files(row['files']))
        results.append({'id': row['id'], 'status': row['status'], 'exit_code': code, 'tail': out[-800:] if code else ''})
    if ident and not results:
        raise ValueError('Không có dòng %s để chạy' % ident)
    save(root, rows)
    return results


def status(root):
    out = []
    for row in load(root):
        files = split_files(row['files'])
        state = row['status']
        if row['files_sha256'] and files_digest(root, files) != row['files_sha256']:
            state = 'stale'
        problems = []
        if state in ('fail', 'stale', 'never-run'):
            problems.append(state)
        if row['kind'] != 'waiver' and not row['red'].startswith('yes'):
            problems.append('never-red')
        out.append({'id': row['id'], 'kind': row['kind'], 'level': row['level'], 'state': state,
                    'red': row['red'] or 'no', 'ok': not problems, 'problems': problems, 'files': files})
    return out


def cover(root, rel):
    rel = Path(rel).as_posix()
    hits = [r['id'] for r in load(root) if rel in split_files(r['files'])]
    return {'file': rel, 'rules': hits, 'status': 'COVERED' if hits else 'NO RULE'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', default='.')
    sub = p.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('add')
    a.add_argument('id')
    a.add_argument('--kind', required=True, choices=KINDS[:-1])
    a.add_argument('--level', required=True, choices=LEVELS[:-1])
    a.add_argument('--files', required=True, help='danh sách file, cách nhau bằng dấu phẩy')
    a.add_argument('--argv', required=True, help='mảng JSON')
    a.add_argument('--note', default='')
    w = sub.add_parser('waive')
    w.add_argument('id')
    w.add_argument('--files', required=True)
    w.add_argument('--reason', required=True)
    r = sub.add_parser('red')
    r.add_argument('id')
    r.add_argument('--copy', required=True, help='bản sao tạm đã cài lỗi, ngoài dự án')
    r.add_argument('--execute-approved', action='store_true')
    u = sub.add_parser('run')
    u.add_argument('id', nargs='?')
    u.add_argument('--execute-approved', action='store_true')
    sub.add_parser('status')
    c = sub.add_parser('cover')
    c.add_argument('file')
    args = p.parse_args()
    if args.cmd in ('red', 'run') and not args.execute_approved:
        p.error('Đọc lệnh trong ledger trước, rồi thêm --execute-approved')
    if args.cmd == 'add':
        out = add(args.root, args.id, args.kind, args.level, split_files(args.files), json.loads(args.argv), args.note)
    elif args.cmd == 'waive':
        out = waive(args.root, args.id, split_files(args.files), args.reason)
    elif args.cmd == 'red':
        out = red(args.root, args.id, args.copy)
    elif args.cmd == 'run':
        out = run(args.root, args.id)
    elif args.cmd == 'status':
        out = status(args.root)
    else:
        out = cover(args.root, args.file)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    bad = (args.cmd == 'status' and not all(x['ok'] for x in out)) or \
          (args.cmd == 'run' and any(x['status'] != 'pass' for x in out)) or \
          (args.cmd == 'red' and not out['red']) or (args.cmd == 'cover' and out['status'] == 'NO RULE')
    return int(bad)


if __name__ == '__main__':
    import sys as _sys
    for _s in (_sys.stdout, _sys.stderr):
        if hasattr(_s, 'reconfigure'):
            _s.reconfigure(encoding='utf-8')  # console Windows mặc định cp1258
    try:
        sys.exit(main())
    except (ValueError, json.JSONDecodeError) as e:
        sys.exit('LỖI: %s' % e)
