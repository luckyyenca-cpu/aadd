"""AADD V6: khởi tạo dự án, định tuyến module, ghi mốc thời gian, đo token/chồng thời gian.
Không sửa gì của AADD 5.6: route.py của 5.6 được import và gọi nguyên trạng.
Dùng: python v6.py {init|route|mark|measure|selftest} ...  (chi tiết: --help từng lệnh)"""
import argparse, json, re, subprocess, sys, unicodedata
from datetime import datetime, timezone
from pathlib import Path

HOME = Path.home()
V6 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HOME / '.aadd' / 'runtime'))

AADD_LINE = 'AADD: 6 (dùng skill `aadd-v6`, agent `aadd2-*`; nói "làm tiếp" để làm việc kế tiếp)'
DOD = """# Định nghĩa "Xong"

Một story chỉ là Done khi có bằng chứng cho mọi mục:

- Mọi tiêu chí nghiệm thu (AC) có test chấp nhận và test đạt.
- Test của điều không được hỏng đã được thấy đỏ một lần.
- Logic mới có unit test.
- Reviewer APPROVE; judge không còn blocker, `eval.py judge` và `eval.py triage` trả mã 0.
- Build/lint (nếu dự án có) đạt.
- Luồng nghiệm thu đã được chạy từ đầu đến cuối trên bản đã tích hợp.
- Có mục "Cách tự kiểm trong 2 phút" (`tu-kiem.md`), ghi rõ phần AI đã kiểm và phần cần người dùng bấm thử.
- Tài liệu liên quan đã cập nhật; không có bí mật hay dữ liệu người thật trong mã, test, log.
"""


def strip(s):
    """Bỏ dấu tiếng Việt, hạ chữ thường: 'Đăng nhập' -> 'dang nhap'."""
    s = unicodedata.normalize('NFD', s.replace('đ', 'd').replace('Đ', 'D'))
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower()


def has(text, phrase):
    return re.search(r'(?<!\w)' + re.escape(phrase) + r'(?!\w)', text) is not None


# Nhận diện rủi ro tiếng Việt nay nằm trong route.py của 5.6 (VI_HIGH), V6 chỉ gọi lại.
UI =['giao dien', 'man hinh', 'bieu mau', 'nut bam', 'bo cuc', 'trang web', 'trang chu', 'hien thi', 'form', 'ui']
UI_EXT = ('.tsx', '.jsx', '.html', '.css', '.vue', '.svelte')
STACK = {'react': 'stack-react'}  # tên phụ thuộc trong package.json -> module V6
ROLE_PREFIX = [  # (tiền tố hoặc tên module 5.6, các vai trò đọc nó)
    ('context-', ['orchestrator']), ('git-scope', ['orchestrator']), ('knowledge-', ['orchestrator']),
    ('product-', ['orchestrator', 'analyst']), ('quality-gate', ['orchestrator', 'reviewer']),
    ('architecture-', ['architect']), ('security-threat', ['architect', 'reviewer']),
    ('engineering-migration', ['architect', 'coder']), ('engineering-', ['coder']),
    ('security-infra', ['devops', 'reviewer']), ('security-container', ['devops', 'reviewer']),
    ('security-', ['coder', 'reviewer']), ('qa-review', ['reviewer']), ('qa-self-eval', ['reviewer']),
    ('qa-', ['tester']), ('devops-', ['devops']),
]
V6_ROLES = {'ui-guide': ['ux-designer', 'coder'], 'stack-react': ['coder', 'reviewer']}


def read_claude_md(root):
    p = Path(root) / 'CLAUDE.md'
    return p.read_text(encoding='utf-8') if p.exists() else ''


def inherited_claude_md(root):
    """CLAUDE.md của dự án và của các thư mục cha (Claude Code nạp cả hai), gần nhất đứng trước."""
    root = Path(root).resolve()
    return '\n'.join(read_claude_md(d) for d in [root, *root.parents])


def v6_made_repo(root):
    r = subprocess.run(['git', '-C', str(root), 'log', '--max-parents=0', '--format=%s'],
                       capture_output=True, text=True, encoding='utf-8')
    return r.returncode == 0 and 'AADD V6: khởi tạo' in r.stdout


def declared(root):
    """Phiên bản AADD khai báo trong CLAUDE.md của dự án hoặc thư mục cha, hoặc None."""
    m = re.search(r'^AADD:\s*(\S+)', inherited_claude_md(root), re.M)
    return m.group(1) if m else None


def stack_evidence(root):
    """Module stack chỉ được nạp khi package.json (sâu tối đa 2 cấp) thật sự khai báo phụ thuộc đó."""
    found = {}
    root = Path(root)
    for pj in [root / 'package.json'] + sorted(root.glob('*/package.json')) + sorted(root.glob('*/*/package.json')):
        if 'node_modules' in pj.parts or not pj.is_file():
            continue
        try:
            data = json.loads(pj.read_text(encoding='utf-8'))
        except (ValueError, OSError):
            continue
        deps = {**data.get('dependencies', {}), **data.get('devDependencies', {})}
        for dep in STACK:
            if dep in deps and dep not in found:
                found[dep] = str(pj.relative_to(root)).replace('\\', '/')
    return found


def roles_of(module):
    for prefix, roles in ROLE_PREFIX:
        if module.startswith(prefix):
            return roles
    return ['orchestrator']


def route(task, paths=(), root='.', risk='R1'):
    import route as r5
    s = strip(task + ' ' + ' '.join(paths))
    base = r5.route(task, list(paths), risk)
    v6 = []
    if any(has(s, k) for k in UI) or any(str(p).lower().endswith(UI_EXT) for p in paths): v6.append('ui-guide')
    stack = stack_evidence(root)
    v6 += [STACK[d] for d in sorted(stack)]
    by_role = {}
    for mod in base['selected']:
        for r in roles_of(mod):
            by_role.setdefault(r, []).append(str(HOME / '.aadd' / 'modules' / (mod + '.md')))
    for mod in v6:
        for r in V6_ROLES[mod]:
            by_role.setdefault(r, []).append(str(V6 / 'modules' / (mod + '.md')))
    return {'risk': base['risk'], 'risk_signals': base['risk_signals'], 'stack_evidence': stack, 'v6_modules': v6,
            'mandatory_5_6': base['mandatory'], 'by_role': {k: by_role[k] for k in sorted(by_role)}}


OVERLAP_PLUGINS = ('planning-with-files@planning-with-files',)  # trùng việc với docs/aadd: hai bộ kế hoạch sẽ lệch nhau


def off_plugins(root):
    """Tắt plugin trùng việc trong .claude/settings.json của dự án; giữ nguyên các khóa khác."""
    p = Path(root) / '.claude' / 'settings.json'
    try:
        d = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    except ValueError:
        return 'settings.json hỏng, không sửa'
    ep = d.setdefault('enabledPlugins', {})
    if all(ep.get(k) is False for k in OVERLAP_PLUGINS):
        return 'unchanged'
    ep.update({k: False for k in OVERLAP_PLUGINS})
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + chr(10), encoding='utf-8')
    return 'updated'


def init(root):
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    out = {'root': str(root)}
    version = declared(root)
    p = root / 'CLAUDE.md'
    text = read_claude_md(root)
    if not version and (root / 'docs' / 'aadd' / 'BACKLOG.md').exists():
        version = 'chưa khai báo, nhưng đã có docs/aadd/BACKLOG.md của bản khác'
    if version and not version.startswith('6'):
        out.update(claude_md='conflict', declared=version,
                   message=f'Dự án đang khai báo AADD: {version}. Không đổi. Người dùng phải nói rõ nếu muốn chuyển.')
        return out, 3
    add = []
    if not version: add.append(AADD_LINE)
    if add:
        head = '' if re.search(r'^## Quy trình\s*$', text, re.M) and version else '## Quy trình\n'
        block = head + '\n'.join(add) + '\n'
        p.write_text((text.rstrip('\n') + '\n\n' if text.strip() else '') + block, encoding='utf-8', newline='')
    out['claude_md'] = ('created' if not text.strip() else 'added') if add else 'unchanged'
    docs = root / 'docs' / 'aadd'
    docs.mkdir(parents=True, exist_ok=True)
    made = []
    for name, body in (('DOD.md', DOD), ('DECISIONS.md', '# Nhật ký quyết định (chỉ thêm, không sửa dòng cũ)\n\n| Ngày | Quyết định | Người quyết | Ghi chú |\n|---|---|---|---|\n'),
                       ('LEARNINGS.md', '# Bài học (đưa vào mọi brief)\n')):
        if not (docs / name).exists():
            (docs / name).write_text(body, encoding='utf-8', newline=''); made.append(name)
    out['docs_created'] = made
    out['plugins_off'] = off_plugins(root)
    inside = subprocess.run(['git', '-C', str(root), 'rev-parse', '--is-inside-work-tree'], capture_output=True, text=True)
    if inside.returncode != 0:
        subprocess.run(['git', '-C', str(root), 'init', '-q'], check=True)
        subprocess.run(['git', '-C', str(root), '-c', 'user.name=AADD', '-c', 'user.email=aadd@local', 'commit', '-q',
                        '--allow-empty', '-m', 'AADD V6: khởi tạo'], check=True)
        out['git'] = 'created'
    else:
        out['git'] = 'existing'
    out['repo_by_v6'] = v6_made_repo(root)
    out['has_backlog'] = (docs / 'BACKLOG.md').exists()
    return out, 0


def done_gate(root, story):
    """Điều còn thiếu trước khi được ghi Done (rỗng = đủ): chốt chặn chung của 5.6 (done.py) + design.md + bước xác minh."""
    import done as d5
    d = Path(root) / 'docs' / 'aadd' / 'stories' / story
    miss = ([] if (d / 'design.md').is_file() else ['design.md']) + d5.gate(root, story)
    tl = d / 'timeline.jsonl'
    marks = [json.loads(x) for x in tl.read_text(encoding='utf-8').splitlines() if x.strip()] if tl.is_file() else []
    start = next((m['t'] for m in marks if m['event'] == 'start'), '')  # mỗi story tự gọi, không hưởng lần gọi của story trước
    if called_skill(root, 'verification-before-completion', start) is False:
        miss.append('chưa gọi skill verification-before-completion cho story này (gọi bằng công cụ Skill rồi làm theo)')
    return miss


def mark(root, story, event):
    p = Path(root) / 'docs' / 'aadd' / 'stories' / story / 'timeline.jsonl'
    p.parent.mkdir(parents=True, exist_ok=True)
    if event == 'done':
        miss = done_gate(root, story)
        if miss:
            return {'error': 'CHƯA ĐƯỢC GHI DONE', 'thieu': miss,
                    'lam_gi': 'Làm đủ các bước còn thiếu ở mục 2 (coder, tester, reviewer, judge là agent aadd2-*), rồi gọi lại.'}
    rec = {'t': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'event': event}
    with p.open('a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    if event == 'preview':
        rec['nhac'] = 'Tin nhắn kế tiếp gửi người dùng phải nói cách mở bản bấm thử (lệnh chạy, địa chỉ) và phần nào là dữ liệu giả.'
    return rec


def _usage(jsonl):
    """Cộng token theo message id (mỗi id lấy bản ghi cuối vì transcript lặp lại khi stream)."""
    last, t0, t1 = {}, None, None
    for line in Path(jsonl).open(encoding='utf-8'):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        ts = o.get('timestamp')
        if ts: t0, t1 = t0 or ts, ts
        m = o.get('message')
        if isinstance(m, dict) and m.get('usage') and m.get('id'):
            last[m['id']] = (m['usage'], m.get('model'))
    tot = {'input': 0, 'cache_write': 0, 'cache_read': 0, 'output': 0}
    models = {}
    for u, model in last.values():
        vals = (u.get('input_tokens', 0), u.get('cache_creation_input_tokens', 0), u.get('cache_read_input_tokens', 0), u.get('output_tokens', 0))
        for k, v in zip(tot, vals): tot[k] += v
        models[model] = models.get(model, 0) + sum(vals)
    tot['total'] = sum(tot.values())
    return {'tokens': tot, 'by_model': models, 'start': t0, 'end': t1, 'api_calls': len(last)}


def _cwd(jsonl):
    with Path(jsonl).open(encoding='utf-8') as f:
        for _, line in zip(range(40), f):
            try:
                c = json.loads(line).get('cwd')
            except ValueError:
                continue
            if c:
                return c
    return None


def proj_dir(root):
    """Thư mục lịch sử phiên của dự án. Đường dẫn dài bị Claude Code cắt tên và thêm mã, nên dò theo tiền tố rồi so cwd."""
    full = Path(root).resolve()
    munged = re.sub(r'[^A-Za-z0-9]', '-', str(full))
    base = HOME / '.claude' / 'projects'
    if (base / munged).is_dir():
        return base / munged
    for d in base.glob(munged[:150] + '*'):
        if any(Path(c).resolve() == full for c in map(_cwd, d.glob('*.jsonl')) if c):
            return d
    return None


def called_skill(root, name, after=''):
    """Đã gọi skill sau mốc `after` (ISO) chưa. None nếu không đọc được lịch sử phiên (môi trường khác) để không chặn nhầm."""
    proj = proj_dir(root)
    if not proj:
        return None
    pat = re.compile(r'"skill":\s*"[^"]*' + re.escape(name) + '"')  # nhận cả tên có tiền tố, vd superpowers:...
    for p in proj.glob('*.jsonl'):
        with p.open(encoding='utf-8', errors='replace') as f:
            for line in f:
                if pat.search(line):
                    try:
                        if (json.loads(line).get('timestamp') or '')[:19] >= after[:19]:
                            return True
                    except ValueError:
                        pass
    return False


def measure(root):
    """Token thực dùng và khoảng chạy của phiên chính + mọi subagent, đọc từ lịch sử phiên của Claude Code."""
    proj = proj_dir(root)
    if not proj:
        return {'error': f'không thấy lịch sử phiên của {Path(root).resolve()}'}
    sessions = []
    for main in sorted(proj.glob('*.jsonl')):
        s = {'session': main.stem, 'main': _usage(main), 'agents': []}
        for a in sorted((proj / main.stem / 'subagents').glob('*.jsonl')):
            meta = {}
            mp = a.with_suffix('.meta.json')
            if mp.exists():
                try: meta = json.loads(mp.read_text(encoding='utf-8'))
                except ValueError: pass
            s['agents'].append({'type': meta.get('agentType'), 'desc': meta.get('description'), **_usage(a)})
        ag = s['agents']
        s['overlaps'] = [[x['desc'], y['desc']] for i, x in enumerate(ag) for y in ag[i + 1:]
                         if x['start'] and y['start'] and x['start'] < y['end'] and y['start'] < x['end']]
        s['total_tokens'] = s['main']['tokens']['total'] + sum(a['tokens']['total'] for a in ag)
        sessions.append(s)
    return {'project': str(proj), 'sessions': sessions, 'total_tokens': sum(s['total_tokens'] for s in sessions)}


def selftest():
    import tempfile
    assert strip('Đăng nhập') == 'dang nhap' and has('trang thai don', 'trang thai') and not has('trang thai', 'trang web')
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / 'CLAUDE.md').write_text('# Ghi chú riêng\nGiữ nguyên dòng này.\n', encoding='utf-8')
        o1, c1 = init(d); o2, c2 = init(d)
        text = (d / 'CLAUDE.md').read_text(encoding='utf-8')
        assert (c1, c2) == (0, 0) and o1['claude_md'] == 'added' and o2['claude_md'] == 'unchanged'
        assert text.count('AADD: 6') == 1 and 'Giữ nguyên dòng này.' in text and o1['git'] == 'created' and o2['git'] == 'existing'
        st = json.loads((d / '.claude' / 'settings.json').read_text(encoding='utf-8'))
        assert st['enabledPlugins']['planning-with-files@planning-with-files'] is False and o2['plugins_off'] == 'unchanged'
        assert route('Thêm nút xoá ghi chú', [], d)['risk'] == 'R1'
        assert route('Cho phép đăng nhập bằng mật khẩu', [], d)['risk'] == 'R2'  # nhận diện tiếng Việt từ route.py 5.6
        assert route('Rà nâng cấp user.db và sao lưu/khôi phục', [], d)['risk'] == 'R2'
        assert route('Sửa màn hình danh sách', [], d)['v6_modules'] == ['ui-guide']
        (d / 'web').mkdir(); (d / 'web' / 'package.json').write_text('{"dependencies":{"react":"19"}}', encoding='utf-8')
        assert route('Thêm nút xoá ghi chú', [], d)['v6_modules'] == ['stack-react']
        for mods in route('Sửa giao diện danh sách', [], d)['by_role'].values():
            assert all(Path(m).is_file() for m in mods), mods
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'CLAUDE.md').write_text('AADD: 5.6 (dùng /aadd-v5)\n', encoding='utf-8')
        o, c = init(d)
        assert c == 3 and (Path(d) / 'CLAUDE.md').read_text(encoding='utf-8') == 'AADD: 5.6 (dùng /aadd-v5)\n'
        inner = Path(d) / 'app'; inner.mkdir()  # khai báo nằm ở thư mục cha (như dự án Lịch trực)
        o, c = init(inner)
        assert c == 3 and not (inner / 'CLAUDE.md').exists() and not (inner / 'docs').exists(), o
    with tempfile.TemporaryDirectory() as d:  # dự án bản cũ chưa khai báo nhưng đã có backlog: không đóng dấu V6
        (Path(d) / 'docs' / 'aadd').mkdir(parents=True)
        (Path(d) / 'docs' / 'aadd' / 'BACKLOG.md').write_text('x', encoding='utf-8')
        o, c = init(d)
        assert c == 3 and not (Path(d) / 'CLAUDE.md').exists(), o
    with tempfile.TemporaryDirectory() as d:  # không ghi được Done khi chưa có test/review/judge
        r = mark(d, 'S1', 'done')
        assert 'error' in r and 'review.md' in r['thieu'] and not (Path(d) / 'docs/aadd/stories/S1/timeline.jsonl').exists(), r
        assert 'event' in mark(d, 'S1', 'start') and 'nhac' in mark(d, 'S1', 'preview')
        assert called_skill(d, 'verification-before-completion') is None  # không có lịch sử phiên thì không chặn
    print('selftest OK')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('init', help='ghi AADD: 6 vào CLAUDE.md (không trùng), tạo docs/aadd và git nếu chưa có')
    p.add_argument('--root', default='.')
    p = sub.add_parser('route', help='mức rủi ro + module theo vai trò cho một story')
    p.add_argument('task'); p.add_argument('--path', action='append', default=[]); p.add_argument('--root', default='.')
    p.add_argument('--risk', choices=['R0', 'R1', 'R2'], default='R1')
    p = sub.add_parser('mark', help='ghi mốc thời gian vào stories/<ID>/timeline.jsonl')
    p.add_argument('story'); p.add_argument('event'); p.add_argument('--root', default='.')
    p = sub.add_parser('measure', help='token thực dùng và các subagent chạy chồng thời gian (đọc lịch sử phiên)')
    p.add_argument('--root', default='.')
    sub.add_parser('selftest')
    a = ap.parse_args()
    code = 0
    if a.cmd == 'init': res, code = init(a.root)
    elif a.cmd == 'route': res = route(a.task, a.path, a.root, a.risk)
    elif a.cmd == 'mark': res = mark(a.root, a.story, a.event); code = 4 if 'error' in res else 0
    elif a.cmd == 'measure': res = measure(a.root)
    else: return selftest()
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(code)


if __name__ == '__main__':
    main()
