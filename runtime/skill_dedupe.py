"""Rà soát skill, agent và lệnh trùng chức năng với AADD để tránh tốn token. Chỉ đọc, trừ `apply --apply` và `restore --apply`.

  python skill_dedupe.py scan [--root .] [--home ~] [--out plan.json]   # xem trước + đề xuất
  python skill_dedupe.py apply --plan plan.json [--only ID,ID] [--apply]  # không có --apply: chỉ in việc sẽ làm
  python skill_dedupe.py restore <thư mục sao lưu> [--apply]              # đưa mọi thứ về chỗ cũ

Đề xuất:
  keep     giữ (AADD hiện hành, hoặc không trùng)
  review   chồng lấn một phần: người dùng tự xem, công cụ không đụng
  disable  trùng phần lớn chức năng với AADD: chuyển ra thư mục sao lưu, khôi phục được
  remove   bản AADD cũ, hoặc bản sao y hệt một skill khác: chuyển ra thư mục sao lưu, khôi phục được
  plugin   skill thuộc plugin: không di chuyển; tắt bằng /plugin trong Claude Code

Không bao giờ xóa vĩnh viễn: `apply` chỉ chuyển thư mục/file vào thư mục sao lưu ngoài mọi thư mục skill,
kèm manifest có SHA-256. Không đụng CLAUDE.md, AGENTS.md, settings, hook. Mức trùng là suy ra từ mô tả,
không phải phán quyết; số token là ước lượng (chưa đo bằng tokenizer).
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

CURRENT_AADD = {'aadd-v5', 'aadd-verify'}
AADD_AGENT = re.compile(r'^aadd2-[\w-]+$')
OLD_AADD = re.compile(r'^(aadd|aadd[-_]?v?\d[\w.-]*|aadd2|agile-ai-driven[\w-]*)$', re.I)
SKIP_DIRS = {'node_modules', '.git', '__pycache__', 'cache', 'sessions', 'logs'}

# Phạm vi chức năng mà AADD (lõi + suite) đã phủ. Từ khóa có cả tiếng Việt có/không dấu và tiếng Anh.
AREAS = {
    'agile': r'agile|scrum|sprint|backlog|user stor|story|kanban|retro|standup',
    'requirements': r'requirement|prd\b|spec(ification)?\b|acceptance criteria|yêu cầu|yeu cau|tiêu chí chấp nhận',
    'architecture': r'architect|system design|kiến trúc|kien truc|adr\b|design doc',
    'coding-workflow': r'implement|feature dev|tdd|test[- ]driven|write code|viết code|lập trình|build feature',
    'testing': r'\btest|qa\b|e2e|unit test|kiểm thử|kiem thu|regression',
    'code-review': r'code review|review (the )?(pr|diff|code|changes)|reviewer|rà soát code|đánh giá code|pull request review',
    'self-eval': r'judge|self[- ]?(eval|review|critique)|tự đánh giá|tu danh gia|second model|critic',
    'model-routing': r'model (select|routing|choice)|chọn model|chon model|opus|sonnet|haiku|which model',
    'verification': r'quality gate|evidence|bằng chứng|verification|verify|formal|invariant|model check|ledger',
    'ui-check': r'playwright|screenshot|viewport|responsive|ui (test|check)|kiểm giao diện|visual',
    'security': r'security|secret|vulnerab|threat model|owasp|bảo mật|bao mat|semgrep|gitleaks',
    'docs': r'documentation|readme|changelog|tài liệu|tai lieu|doc writer|write docs',
    'devops': r'deploy|ci/cd|\bci\b|pipeline|docker|release|devops',
    'orchestration': r'orchestrat|multi[- ]agent|subagent|workflow|điều phối|dieu phoi|planner|coordinator',
    'overnight': r'overnight|autonomous|long[- ]running|unattended|chạy dài|qua đêm|/loop',
    'reporting': r'report|báo cáo|bao cao|dashboard|summary of sprint',
}
# Phạm vi AADD làm chủ: skill khác làm cùng việc này gần như chắc chắn trùng.
# Phạm vi còn lại (docs, devops, security, ui-check, reporting) AADD chỉ chạm nhẹ: skill chuyên sâu ở đó thường bổ sung.
CORE = {'agile', 'requirements', 'architecture', 'coding-workflow', 'testing', 'code-review', 'self-eval',
        'model-routing', 'verification', 'orchestration', 'overnight'}


def estimate_tokens(text):
    """Ước lượng thô: ~4 ký tự ASCII/token, ~1,5 ký tự ngoài ASCII/token (tiếng Việt có dấu tốn hơn)."""
    ascii_n = sum(1 for c in text if ord(c) < 128)
    return int(round(ascii_n / 4 + (len(text) - ascii_n) / 1.5))


def frontmatter(text):
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n', text, re.S)
    if not m:
        return {}, text
    meta = {}
    key = None
    for line in m.group(1).splitlines():
        kv = re.match(r'^([A-Za-z_][\w-]*):\s*(.*)$', line)
        if kv:
            key = kv.group(1)
            meta[key] = kv.group(2).strip().strip('"\'')
        elif key and line.startswith((' ', '\t')):
            meta[key] = (meta[key] + ' ' + line.strip()).strip()
    return meta, text[m.end():]


def areas_of(text):
    low = text.lower()
    return sorted(a for a, rx in AREAS.items() if re.search(rx, low))


def sha_tree(path):
    h = hashlib.sha256()
    if path.is_file():
        h.update(path.read_bytes())
        return h.hexdigest()
    for p in sorted(path.rglob('*')):
        if p.is_file() and not p.is_symlink():
            h.update(p.relative_to(path).as_posix().encode('utf-8') + b'\0' + p.read_bytes())
    return h.hexdigest()


def roots(root, home):
    out = []
    """(phạm vi, loại, thư mục gốc, client). Client gắn với thư mục gốc đang quét, không suy từ tên thư mục tổ tiên."""
    for scope, base in (('project', root), ('user', home)):
        out += [(scope, 'skill', base / '.claude/skills', 'claude'), (scope, 'agent', base / '.claude/agents', 'claude'),
                (scope, 'command', base / '.claude/commands', 'claude'), (scope, 'skill', base / '.agents/skills', 'codex'),
                (scope, 'skill', base / '.codex/skills', 'codex')]
    out.append(('plugin', 'skill', home / '.claude/plugins', 'claude'))
    return out


SKILL_ROOT_PARTS = (('.claude', 'skills'), ('.claude', 'agents'), ('.claude', 'commands'), ('.agents', 'skills'), ('.codex', 'skills'))


def under_skill_root(path):
    parts = Path(path).resolve().parts
    return any(parts[i:i + 2] == pair for i in range(len(parts) - 1) for pair in SKILL_ROOT_PARTS) and len(parts) >= 3


def discover(root, home):
    items, issues = [], []
    seen = set()
    for scope, kind, base, client in roots(root, home):
        if base.is_symlink():
            issues.append({'path': str(base), 'reason': 'thư mục liên kết, không duyệt'})
            continue
        if not base.is_dir():
            continue
        if scope == 'plugin':
            files = []
            for parent, dirs, names in os.walk(base, followlinks=False):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS - {'cache'}]  # plugin nằm trong plugins/cache
                if 'SKILL.md' in names and Path(parent).parent.name == 'skills':
                    files.append(Path(parent) / 'SKILL.md')
        elif kind == 'skill':
            files = sorted(p / 'SKILL.md' for p in base.iterdir() if p.is_dir() and not p.is_symlink() and (p / 'SKILL.md').is_file())
        else:
            files = sorted(p for p in base.rglob('*.md') if p.is_file() and not p.is_symlink())
        for f in files:
            physical = f.resolve()
            if physical in seen:  # dự án trùng thư mục người dùng, hoặc hai gốc trỏ cùng chỗ
                continue
            seen.add(physical)
            try:
                if f.stat().st_size > 1_000_000:
                    raise ValueError
                text = f.read_text(encoding='utf-8', errors='replace')
            except (OSError, ValueError):
                issues.append({'path': str(f), 'reason': 'không đọc được hoặc quá lớn'})
                continue
            meta, body = frontmatter(text)
            unit = f.parent if kind == 'skill' else f
            name = meta.get('name') or (f.parent.name if kind == 'skill' else f.stem)
            desc = meta.get('description', '')
            items.append({
                'scope': scope, 'kind': kind, 'client': client, 'name': name, 'path': str(unit), 'description': desc[:300],
                '_text': text,
                'sha256': sha_tree(unit),
                'tokens_always': estimate_tokens(name + ' ' + desc),
                'tokens_on_use': estimate_tokens(text),
                'areas': areas_of(name + ' ' + desc),
            })
    return items, issues


def words(text):
    return {w for w in re.findall(r'[\wÀ-ỹ]{4,}', text.lower())}


def classify(items):
    by_hash = {}
    for it in items:
        by_hash.setdefault((it['client'], it['kind'], it['sha256']), []).append(it)
    scope_rank = {'user': 0, 'project': 1, 'plugin': 2}
    for i, it in enumerate(items):
        it['id'] = 'K%d' % (i + 1)
    for it in items:
        name = it['name']
        aadd_own = name in CURRENT_AADD or (it['kind'] == 'agent' and AADD_AGENT.match(name))
        twins = sorted(by_hash[(it['client'], it['kind'], it['sha256'])], key=lambda x: (scope_rank[x['scope']], x['path']))
        overlap = [a for a in it['areas'] if a in CORE]
        it['aadd_overlap'] = round(len(overlap) / len(it['areas']), 2) if it['areas'] else 0.0
        versions = {x['sha256'] for x in items if x['kind'] == it['kind'] and x['client'] == it['client'] and x['name'] == name and x['scope'] != 'plugin'}
        if it['scope'] == 'plugin':
            it['action'], it['why'] = 'plugin', 'skill của plugin: tắt bằng /plugin nếu trùng, công cụ không di chuyển'
            if aadd_own or it['aadd_overlap'] >= 0.6:
                it['why'] = 'trùng %d%% phạm vi với AADD; ' % (it['aadd_overlap'] * 100) + it['why']
        elif len(twins) > 1 and twins[0] is not it:
            it['action'], it['why'] = 'remove', 'bản sao y hệt %s, cùng client %s (giữ bản đó)' % (twins[0]['path'], it['client'])
        elif aadd_own and len(versions) > 1:
            it['action'], it['why'] = 'review', 'có %d bản %s khác nhau (user/project); giữ bản mới nhất, gỡ bản kia' % (len(versions), name)
        elif aadd_own:
            it['action'], it['why'] = 'keep', 'AADD hiện hành'
        elif OLD_AADD.match(name) or (it['kind'] == 'agent' and re.match(r'^aadd[\w-]*$', name)):
            it['action'], it['why'] = 'remove', 'bản AADD cũ, đã được aadd-v5 thay thế'
        elif not it['areas']:
            it['action'], it['why'] = 'keep', 'không nhận ra phạm vi trùng với AADD (có thể là skill riêng của dự án)'
        elif it['aadd_overlap'] >= 0.6 and len(it['areas']) >= 2:
            it['action'], it['why'] = 'disable', 'trùng phạm vi với AADD: %s' % ', '.join(overlap)
        elif overlap:
            it['action'], it['why'] = 'review', 'chồng lấn một phần với AADD: %s' % ', '.join(overlap)
        else:
            it['action'], it['why'] = 'keep', 'bổ sung cho AADD (%s)' % ', '.join(it['areas'])
    # Bộ skill (ví dụ 100x, 100x-judge, 100x-status...): skill phụ đi theo skill chính, gỡ lẻ sẽ để lại skill hỏng.
    for main in [x for x in items if x['kind'] == 'skill' and x['scope'] != 'plugin' and x['action'] in ('disable', 'remove')]:
        family = [x for x in items if x is not main and x['kind'] == 'skill' and x['scope'] == main['scope']
                  and x['name'].startswith(main['name'] + '-') and x['action'] in ('keep', 'review')
                  and x['name'] not in CURRENT_AADD]
        mention = re.compile(r'(?<![\w-])/?%s(?![\w-])' % re.escape(main['name']))
        for x in family:
            x['bundle'] = main['name']
            if mention.search(x['_text']):
                x['action'] = main['action']
                x['why'] = 'thuộc bộ %s (%s): nội dung gọi tới %s; giữ lẻ sẽ hỏng khi bộ chính bị gỡ' % (main['name'], main['id'], main['name'])
            else:
                x['action'] = 'review'
                x['why'] = 'chung tiền tố với %s (%s) nhưng nội dung không nhắc tới nó; chưa xác minh là cùng bộ' % (main['name'], main['id'])
        if family:
            main['bundle'] = main['name']
    # Cặp skill ngoài AADD giống nhau về mô tả (trùng nhau, không chỉ trùng AADD).
    pairs = []
    others = [x for x in items if x['action'] in ('review', 'disable', 'keep') and x['description'] and x['name'] not in CURRENT_AADD]
    for i, a in enumerate(others):
        for b in others[i + 1:]:
            wa, wb = words(a['description']), words(b['description'])
            if wa and wb:
                j = len(wa & wb) / len(wa | wb)
                if j >= 0.5:
                    pairs.append({'a': a['id'], 'b': b['id'], 'similarity': round(j, 2)})
    return pairs


def scan(root='.', home=None):
    root = Path(root).resolve()
    home = Path(home or Path.home()).resolve()
    items, issues = discover(root, home)
    pairs = classify(items)
    for x in items:
        x.pop('_text', None)
    total = sum(x['tokens_always'] for x in items)
    saved = sum(x['tokens_always'] for x in items if x['action'] in ('disable', 'remove'))
    return {
        'root': str(root), 'home': str(home), 'created': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
        'items': items, 'similar_pairs': pairs, 'limitations': issues,
        'tokens': {'always_loaded_total': total, 'always_loaded_saved_if_applied': saved,
                   'note': 'ước lượng thô từ số ký tự; mô tả luôn nạp vào mỗi phiên, nội dung nạp khi skill được dùng'},
        'summary': {a: sum(1 for x in items if x['action'] == a) for a in ('keep', 'review', 'disable', 'remove', 'plugin')},
        'applied': False,
    }


def table(plan):
    lines = ['%-4s %-8s %-8s %-7s %6s %6s  %-28s %s' % ('ID', 'ĐỀ XUẤT', 'PHẠM VI', 'LOẠI', 'TK/LUÔN', 'TK/DÙNG', 'TÊN', 'LÝ DO')]
    for x in sorted(plan['items'], key=lambda x: ('remove', 'disable', 'review', 'plugin', 'keep').index(x['action'])):
        lines.append('%-4s %-8s %-8s %-7s %6d %6d  %-28s %s' % (x['id'], x['action'], x['scope'], x['kind'], x['tokens_always'], x['tokens_on_use'], x['name'][:28], x['why']))
    t = plan['tokens']
    lines.append('')
    lines.append('Token luôn nạp (ước lượng): %d; bớt khoảng %d nếu áp dụng disable/remove.' % (t['always_loaded_total'], t['always_loaded_saved_if_applied']))
    for p in plan['similar_pairs']:
        lines.append('Mô tả giống nhau %.0f%%: %s và %s' % (p['similarity'] * 100, p['a'], p['b']))
    return '\n'.join(lines)


def inside(path, bases):
    p = Path(path).resolve()
    return any(p.is_relative_to(b.resolve()) for b in bases)


def select(plan, only):
    """only=None: mọi mục disable/remove. Có only: mỗi giá trị phải khớp ID, tên hoặc tên bộ; sai một cái là dừng."""
    movable = ('disable', 'remove')
    if only is None:
        return [x for x in plan['items'] if x['action'] in movable]
    tokens = {o.strip() for o in only if o and o.strip()}
    if not tokens:
        raise ValueError('--only rỗng: ghi ID, tên skill hoặc tên bộ')
    chosen, unknown, bad = {}, [], []
    for t in sorted(tokens):
        hits = [x for x in plan['items'] if t in (x['id'], x['name'], x.get('bundle'))]
        if not hits:
            unknown.append(t)
        for x in hits:
            bundle_member = x.get('bundle') == t and x['name'] != t
            if x['action'] in movable or (bundle_member and x['action'] == 'review'):
                chosen[x['id']] = x  # gọi đúng tên bộ là người dùng đã xác nhận quan hệ
            elif x['id'] == t or x['name'] == t:
                bad.append('%s (%s)' % (t, x['action']))
    if unknown:
        raise ValueError('Không tìm thấy trong plan: %s. Không di chuyển gì.' % ', '.join(unknown))
    if bad:
        raise ValueError('Chỉ di chuyển mục disable/remove; %s không phải. Không di chuyển gì.' % ', '.join(bad))
    return [x for x in plan['items'] if x['id'] in chosen]


def write_json(path, data):
    tmp = path.with_suffix('.tmp')
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def apply(plan, only=None, backup_dir=None, execute=False):
    root, home = Path(plan['root']), Path(plan['home'])
    allowed = [b for s, k, b, c in roots(root, home) if s != 'plugin']
    chosen = select(plan, only)
    steps, problems = [], []
    for x in chosen:
        src = Path(x['path'])
        if x.get('scope') == 'plugin' or not inside(src, allowed) or not under_skill_root(src) or src.name in ('CLAUDE.md', 'AGENTS.md') or src.is_symlink():
            problems.append('%s: đường dẫn ngoài thư mục skill/agent/command, bỏ qua' % x['id'])
            continue
        if not src.exists():
            problems.append('%s: không còn ở %s' % (x['id'], src))
            continue
        if sha_tree(src) != x['sha256']:
            problems.append('%s: nội dung đã đổi từ lúc scan, chạy scan lại' % x['id'])
            continue
        steps.append(x)
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    dest_root = (Path(backup_dir or home / '.aadd/backups') / ('skills-' + stamp)).resolve()
    if inside(dest_root, allowed) or under_skill_root(dest_root):
        raise ValueError('Thư mục sao lưu không được nằm trong thư mục skill')
    preview = [{'id': x['id'], 'action': x['action'], 'from': x['path'], 'to': str(dest_root / x['id'] / Path(x['path']).name)} for x in steps]
    result = {'applied': False, 'backup': str(dest_root), 'moves': preview, 'problems': problems,
              'restore': 'python skill_dedupe.py restore "%s" --apply' % dest_root}
    if not execute:
        result['note'] = 'Xem trước. Thêm --apply để chuyển các mục trên vào thư mục sao lưu.'
        return result
    if problems:
        raise ValueError('Dừng vì có vấn đề: ' + '; '.join(problems))
    dest_root.mkdir(parents=True)
    # Nhật ký ghi trước khi chuyển: bị ngắt ở đâu thì restore vẫn biết mục nào có thể đã rời chỗ cũ.
    journal = {'format': 2, 'root': str(root), 'home': str(home), 'backup': str(dest_root),
               'entries': [{**m, 'sha256': x['sha256'], 'name': x['name'], 'kind': x['kind'], 'state': 'planned'} for x, m in zip(steps, preview)]}
    path = dest_root / 'manifest.json'
    write_json(path, journal)
    for e in journal['entries']:
        e['state'] = 'moving'
        write_json(path, journal)
        target = Path(e['to'])
        target.parent.mkdir(parents=True)
        shutil.move(e['from'], target)
        if sha_tree(target) != e['sha256']:
            raise ValueError('Bản sao lưu %s không khớp hash; dừng. Chạy restore để đưa về.' % target)
        e['state'] = 'moved'
        write_json(path, journal)
    result['applied'] = True
    result['note'] = 'Đã chuyển %d mục. Khởi động lại Claude Code để danh sách skill cập nhật.' % len(journal['entries'])
    return result


def restore(backup, execute=False):
    backup = Path(backup).resolve()
    data = json.loads((backup / 'manifest.json').read_text(encoding='utf-8'))
    entries = data['entries'] if isinstance(data, dict) else [{**m, 'state': 'moved'} for m in data]  # manifest 5.4 là list
    allowed = None
    if isinstance(data, dict):
        allowed = [b for s, k, b, c in roots(Path(data['root']), Path(data['home'])) if s != 'plugin']
    steps, problems, skipped = [], [], []
    for e in entries:
        src, dst = Path(e['to']), Path(e['from'])
        if not src.resolve().is_relative_to(backup) or src.resolve() == backup:
            problems.append('%s: đường dẫn sao lưu %s nằm ngoài %s' % (e['id'], src, backup))
            continue
        if not under_skill_root(dst) or (allowed and not inside(dst, allowed)) or dst.name in ('CLAUDE.md', 'AGENTS.md'):
            problems.append('%s: đích %s không phải thư mục skill/agent/command ban đầu' % (e['id'], dst))
            continue
        if e.get('state') == 'planned':
            skipped.append('%s: chưa bị chuyển' % e['id'])
            continue
        if not src.exists():
            if dst.exists() and sha_tree(dst) == e['sha256']:
                skipped.append('%s: vẫn ở chỗ cũ (bị ngắt trước khi chuyển)' % e['id'])
            else:
                # Mất ở cả hai nơi: không được coi là khôi phục xong. Nêu đúng đường dẫn để người dùng tìm lại.
                problems.append('%s (%s): MẤT ở cả hai nơi. Cần phục hồi %s (SHA-256 %s); không thấy ở %s. '
                                'Nếu đã chạy apply lần nữa sau khi bị ngắt, khôi phục bản sao lưu sau trước.'
                                % (e['id'], e.get('state', '?'), dst, e['sha256'][:16], src))
            continue
        if dst.exists():
            problems.append('%s: %s đã có, không ghi đè' % (e['id'], dst))
            continue
        if sha_tree(src) != e['sha256']:
            problems.append('%s: bản sao lưu đã bị sửa (SHA-256 khác manifest)' % e['id'])
            continue
        steps.append(e)
    result = {'applied': False, 'moves': [{'id': m['id'], 'from': m['to'], 'to': m['from']} for m in steps],
              'problems': problems, 'skipped': skipped}
    if not execute:
        result['note'] = 'Xem trước. Thêm --apply để khôi phục.'
        return result
    if problems:
        raise ValueError('Dừng vì có vấn đề: ' + '; '.join(problems))
    for m in steps:
        Path(m['from']).parent.mkdir(parents=True, exist_ok=True)
        shutil.move(m['to'], m['from'])
        if sha_tree(Path(m['from'])) != m['sha256']:
            raise ValueError('%s: khôi phục xong nhưng hash khác; kiểm tra thủ công' % m['from'])
    result['applied'] = True
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('scan')
    s.add_argument('--root', default='.')
    s.add_argument('--home', default=str(Path.home()))
    s.add_argument('--out', help='ghi plan JSON để dùng với apply')
    s.add_argument('--json', action='store_true')
    a = sub.add_parser('apply')
    a.add_argument('--plan', required=True)
    a.add_argument('--only', help='chỉ các mục này: ID (K3), tên skill hoặc tên bộ, cách nhau bằng dấu phẩy')
    a.add_argument('--backup-dir')
    a.add_argument('--apply', action='store_true')
    r = sub.add_parser('restore')
    r.add_argument('backup')
    r.add_argument('--apply', action='store_true')
    args = p.parse_args()
    if args.cmd == 'scan':
        plan = scan(args.root, args.home)
        if args.out:
            Path(args.out).write_text(json.dumps(plan, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        print(json.dumps(plan, indent=2, ensure_ascii=False) if args.json else table(plan))
        return 0
    if args.cmd == 'apply':
        plan = json.loads(Path(args.plan).read_text(encoding='utf-8'))
        out = apply(plan, args.only.split(',') if args.only is not None else None, args.backup_dir, args.apply)
    else:
        out = restore(args.backup, args.apply)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):
        if hasattr(_s, 'reconfigure'):
            _s.reconfigure(encoding='utf-8')  # console Windows mặc định cp1258
    try:
        sys.exit(main())
    except (ValueError, OSError) as e:
        sys.exit('LỖI: %s' % e)
