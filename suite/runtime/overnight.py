"""Hàng rào cho phiên chạy dài không giám sát (overnight). Không tự lập lịch, không chạy agent.

Người dùng tự bật bằng /loop. Mỗi lượt, trước khi làm gì, orchestrator gọi `overnight.py check`:
CONTINUE thì làm tiếp đúng một story trong danh sách; STOP thì dừng loop và viết báo cáo.

  python overnight.py start --hours 8 --stories S-004,S-005 --paths src/,tests/ --max-fix 3
  python overnight.py check
  python overnight.py fix S-004          # ghi một vòng sửa; vượt --max-fix thì story bị chặn
  python overnight.py stop --reason "xong"
"""
import argparse
import datetime
import json
import posixpath
import re
import subprocess
import sys
from pathlib import Path

STATE = Path('docs/aadd/overnight.json')
MAX_HOURS = 12
ALWAYS_ALLOWED = ('docs/aadd/',)
FORBIDDEN = ['git push', 'deploy production', 'cài package hoặc công cụ', 'gọi dịch vụ trả phí', 'gửi dữ liệu ra ngoài',
             'sửa CLAUDE.md/AGENTS.md', 'đổi cấu hình model', 'xóa file ngoài phạm vi', 'hỏi người dùng rồi chờ']


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def git(root, *args):
    return subprocess.check_output(['git', *args], cwd=root, stderr=subprocess.DEVNULL).decode().strip()


def scope_entry(root, raw):
    """File: khớp đúng đường dẫn. Thư mục (có '/' cuối hoặc đang là thư mục): khớp theo thành phần đường dẫn."""
    p = raw.strip().replace('\\', '/')
    if not p or p.startswith('/') or re.match(r'^[A-Za-z]:', p):
        raise ValueError('Phạm vi phải là đường dẫn tương đối trong dự án: %r' % raw)
    is_dir = p.endswith('/') or (Path(root) / p).is_dir()
    norm = posixpath.normpath(p)
    if norm == '.' or norm == '..' or norm.startswith('../'):
        raise ValueError('Phạm vi không được ra ngoài dự án hoặc là cả dự án: %r' % raw)
    return {'path': norm + '/' if is_dir else norm, 'kind': 'dir' if is_dir else 'file'}


def in_scope(f, entries):
    for e in entries:
        if (e['kind'] == 'file' and f == e['path']) or (e['kind'] == 'dir' and f.startswith(e['path'])):
            return True
    return any(f.startswith(a) for a in ALWAYS_ALLOWED)


def fix_rounds(root, data, ident):
    """Số vòng sửa của story, lấy số lớn nhất trong: bộ đếm của phiên, số file judge, số lần review CẦN SỬA."""
    d = Path(root) / 'docs/aadd/stories' / ident
    judges = len(list(d.glob('judge-*.md'))) if d.is_dir() else 0
    review = d / 'review.md'
    needs = len(re.findall(r'CẦN SỬA', review.read_text(encoding='utf-8'))) if review.is_file() else 0
    recorded = data.get('fixes', {}).get(ident, 0)
    return max(recorded, needs, judges - data.get('judges_at_start', {}).get(ident, 0))


def start(root, hours, stories, paths, max_fix=3, branch=None):
    if not 0 < hours <= MAX_HOURS:
        raise ValueError('Thời lượng phải trong (0, %d] giờ' % MAX_HOURS)
    if not stories or not paths:
        raise ValueError('Cần danh sách story và thư mục được phép sửa')
    path = Path(root) / STATE
    if path.is_file() and json.loads(path.read_text(encoding='utf-8')).get('active'):
        raise ValueError('Đang có phiên overnight; chạy stop trước')
    base = git(root, 'rev-parse', 'HEAD')
    current = git(root, 'rev-parse', '--abbrev-ref', 'HEAD')
    if branch and current != branch:
        raise ValueError('Đang ở nhánh %s, phiên yêu cầu %s' % (current, branch))
    data = {'active': True, 'started': now().isoformat(), 'ends': (now() + datetime.timedelta(hours=hours)).isoformat(),
            'base': base, 'branch': current, 'stories': stories, 'scope': [scope_entry(root, p) for p in paths],
            'max_fix_rounds': max_fix, 'fixes': {}, 'forbidden': FORBIDDEN, 'ticks': 0}
    data['judges_at_start'] = {s: len(list((Path(root) / 'docs/aadd/stories' / s).glob('judge-*.md'))) for s in stories}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return data


def changed(root, base):
    files = set(git(root, 'diff', '--name-only', base).splitlines())
    files |= set(git(root, 'ls-files', '--others', '--exclude-standard').splitlines())
    return sorted(f for f in files if f)


def check(root):
    path = Path(root) / STATE
    if not path.is_file():
        return {'decision': 'STOP', 'reasons': ['không có phiên overnight nào được bật']}
    data = json.loads(path.read_text(encoding='utf-8'))
    reasons = []
    if not data.get('active'):
        reasons.append('phiên đã dừng')
    if now() >= datetime.datetime.fromisoformat(data['ends']):
        reasons.append('hết giờ (%s)' % data['ends'])
    branch = git(root, 'rev-parse', '--abbrev-ref', 'HEAD')
    if branch != data['branch']:
        reasons.append('đã đổi nhánh: %s' % branch)
    try:
        git(root, 'merge-base', '--is-ancestor', data['base'], 'HEAD')
    except subprocess.CalledProcessError:
        reasons.append('lịch sử bị viết lại so với commit gốc')
    if 'scope' not in data:
        reasons.append('file trạng thái cũ (trước 5.3) không có phạm vi theo loại; chạy stop rồi start lại')
    outside = [f for f in changed(root, data['base']) if not in_scope(f, data.get('scope', []))]
    if outside:
        reasons.append('sửa ngoài phạm vi: %s' % ', '.join(outside[:10]))
    try:
        upstream = git(root, 'rev-parse', '--abbrev-ref', '@{u}')
        ours = set(git(root, 'rev-list', '%s..HEAD' % data['base']).split())
        remote = set(git(root, 'rev-list', '%s..%s' % (data['base'], upstream)).split())
        if ours & remote:
            reasons.append('commit của phiên đã có trên %s: có dấu hiệu đã push' % upstream)
    except subprocess.CalledProcessError:
        pass
    limit = data['max_fix_rounds']
    rounds = {s: fix_rounds(root, data, s) for s in data['stories']}
    exhausted = sorted(s for s, n in rounds.items() if n >= limit)
    open_stories = [s for s in data['stories'] if s not in exhausted]
    if not open_stories:
        reasons.append('mọi story đã dùng hết %d vòng sửa: %s' % (limit, ', '.join(exhausted)))
    data['ticks'] = data.get('ticks', 0) + 1
    if reasons and data.get('active'):
        data['active'] = False
        data['stopped'] = now().isoformat()
        data['stop_reasons'] = reasons
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return {'decision': 'STOP' if reasons else 'CONTINUE', 'reasons': reasons, 'stories': open_stories,
            'blocked_stories': exhausted, 'fix_rounds': rounds,
            'ends': data['ends'], 'forbidden': data['forbidden'], 'max_fix_rounds': limit}


def fix(root, ident):
    """Ghi một vòng sửa cho story. Trả về số vòng và story có còn được sửa tiếp không."""
    path = Path(root) / STATE
    data = json.loads(path.read_text(encoding='utf-8'))
    if ident not in data['stories']:
        raise ValueError('%s không thuộc phiên overnight này' % ident)
    data.setdefault('fixes', {})[ident] = data['fixes'].get(ident, 0) + 1
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    n = fix_rounds(root, data, ident)
    return {'story': ident, 'fix_rounds': n, 'max_fix_rounds': data['max_fix_rounds'],
            'may_continue': n < data['max_fix_rounds']}


def stop(root, reason):
    path = Path(root) / STATE
    data = json.loads(path.read_text(encoding='utf-8'))
    data.update(active=False, stopped=now().isoformat(), stop_reasons=[reason])
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--root', default='.')
    sub = p.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('start')
    s.add_argument('--hours', type=float, required=True)
    s.add_argument('--stories', required=True)
    s.add_argument('--paths', required=True)
    s.add_argument('--max-fix', type=int, default=3)
    s.add_argument('--branch')
    sub.add_parser('check')
    f = sub.add_parser('fix')
    f.add_argument('id')
    t = sub.add_parser('stop')
    t.add_argument('--reason', default='người dùng dừng')
    a = p.parse_args()
    if a.cmd == 'start':
        out = start(a.root, a.hours, a.stories.split(','), a.paths.split(','), a.max_fix, a.branch)
    elif a.cmd == 'check':
        out = check(a.root)
    elif a.cmd == 'fix':
        out = fix(a.root, a.id)
    else:
        out = stop(a.root, a.reason)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    if a.cmd == 'fix':
        return int(not out['may_continue'])
    return int(a.cmd == 'check' and out['decision'] != 'CONTINUE')


if __name__ == '__main__':
    import sys as _sys
    for _s in (_sys.stdout, _sys.stderr):
        if hasattr(_s, 'reconfigure'):
            _s.reconfigure(encoding='utf-8')  # console Windows mặc định cp1258
    try:
        sys.exit(main())
    except (ValueError, subprocess.CalledProcessError, OSError) as e:
        sys.exit('LỖI: %s' % e)
