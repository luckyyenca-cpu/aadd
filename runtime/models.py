"""Chọn model cho từng nhiệm vụ AADD. Không gọi mạng, không đổi model của phiên chính.

Cấu hình: <dự án>/.aadd/config.json ghi đè ~/.aadd/config.json, từng khóa một.
Các bảng gói là điểm khởi đầu chưa được đo token; người dùng chỉnh lại theo thực tế.
"""
import argparse
import json
import os
from pathlib import Path

TIERS = ['haiku', 'sonnet', 'opus', 'fable']
ROLES = ['analyst', 'architect', 'ux-designer', 'coder', 'tester', 'reviewer',
         'judge', 'doc-writer', 'devops', 'researcher', 'quick']

# Gói -> trần (model mạnh nhất được dùng) + model mặc định cho từng vai trò.
PLANS = {
    'pro': {'cap': 'opus', 'judge_rounds': 1, 'roles': {
        'analyst': 'sonnet', 'architect': 'opus', 'ux-designer': 'sonnet', 'coder': 'sonnet',
        'tester': 'sonnet', 'reviewer': 'opus', 'judge': 'opus', 'doc-writer': 'haiku',
        'devops': 'sonnet', 'researcher': 'haiku', 'quick': 'haiku'}},
    'max': {'cap': 'fable', 'judge_rounds': 2, 'roles': {
        'analyst': 'sonnet', 'architect': 'opus', 'ux-designer': 'sonnet', 'coder': 'opus',
        'tester': 'sonnet', 'reviewer': 'opus', 'judge': 'fable', 'doc-writer': 'haiku',
        'devops': 'sonnet', 'researcher': 'sonnet', 'quick': 'haiku'}},
    'ultra': {'cap': 'fable', 'judge_rounds': 3, 'roles': {
        'analyst': 'opus', 'architect': 'fable', 'ux-designer': 'opus', 'coder': 'opus',
        'tester': 'opus', 'reviewer': 'fable', 'judge': 'fable', 'doc-writer': 'sonnet',
        'devops': 'opus', 'researcher': 'sonnet', 'quick': 'sonnet'}},
}
ALIASES = {'tiet-kiem': 'pro', 'can-bang': 'max', 'toi-da': 'ultra', 'max5x': 'max', 'max20x': 'ultra'}
DEFAULT_PLAN = 'pro'
# Vai trò cần suy luận sâu được nâng tối thiểu lên opus ở R2 (nếu trần cho phép).
R2_FLOOR = {'architect', 'reviewer', 'judge', 'coder'}
# Vai trò được hạ xuống model nhanh ở R0.
R0_QUICK = {'doc-writer', 'researcher', 'tester', 'coder'}
# Story R1 <= 1 điểm: chỉ hạ vai trò không viết logic.
SMALL_QUICK = {'doc-writer', 'researcher'}


def rank(model):
    if model not in TIERS:
        raise ValueError('Model không hợp lệ: %s (dùng %s)' % (model, ', '.join(TIERS)))
    return TIERS.index(model)


def plan_name(name):
    name = ALIASES.get(name, name)
    if name not in PLANS:
        raise ValueError('Gói không hợp lệ: %s (dùng pro, max, ultra)' % name)
    return name


def config_paths(root='.', home=None):
    home = Path(home) if home else Path.home()
    return [home / '.aadd' / 'config.json', Path(root) / '.aadd' / 'config.json']


def load_config(root='.', home=None):
    merged = {'plan': DEFAULT_PLAN, 'roles': {}, 'avoid': []}
    sources = []
    for path in config_paths(root, home):
        if path.is_file():
            data = json.loads(path.read_text(encoding='utf-8'))
            if not isinstance(data, dict):
                raise ValueError('Cấu hình phải là object JSON: %s' % path)
            if 'plan' in data:
                merged['plan'] = plan_name(data['plan'])
            merged['roles'].update(data.get('roles', {}))
            if 'avoid' in data:
                merged['avoid'] = list(data['avoid'])
            sources.append(str(path))
    for role, model in merged['roles'].items():
        if role not in ROLES:
            raise ValueError('Vai trò không hợp lệ trong cấu hình: %s' % role)
        rank(model)
    merged['sources'] = sources
    return merged


def pick(role, risk='R1', points=None, attempt=1, builder=None, config=None):
    """Trả về model cho một nhiệm vụ, kèm lý do từng bước để người dùng kiểm."""
    if role not in ROLES:
        raise ValueError('Vai trò không hợp lệ: %s' % role)
    if risk not in ('R0', 'R1', 'R2'):
        raise ValueError('Risk không hợp lệ')
    if type(attempt) is not int or attempt < 1:
        raise ValueError('attempt phải là số nguyên >= 1')
    config = config or {'plan': DEFAULT_PLAN, 'roles': {}, 'avoid': []}
    plan = PLANS[plan_name(config['plan'])]
    cap = rank(plan['cap'])
    reasons = []
    if role in config.get('roles', {}):
        model = config['roles'][role]
        reasons.append('cấu hình của người dùng chọn %s cho %s' % (model, role))
        pinned = True
    else:
        model = plan['roles'][role]
        reasons.append('gói %s: %s dùng %s' % (config['plan'], role, model))
        pinned = False
    if not pinned:
        if risk == 'R2' and role in R2_FLOOR and rank(model) < rank('opus') <= cap:
            model = 'opus'
            reasons.append('R2: nâng lên opus cho vai trò cần suy luận sâu')
        small = risk == 'R0' or (points is not None and points <= 1 and risk == 'R1' and role in SMALL_QUICK)
        if small and role in R0_QUICK:
            quick = config.get('roles', {}).get('quick', plan['roles']['quick'])
            if rank(quick) < rank(model):
                model = quick
                reasons.append('việc nhỏ (R0 hoặc <= 1 điểm): dùng model nhanh %s' % quick)
        if role == 'coder' and attempt >= 3 and rank(model) < cap:
            model = TIERS[rank(model) + 1]
            reasons.append('lần sửa thứ %d: nâng một bậc lên %s' % (attempt, model))
    self_review = False
    if role == 'judge':
        if not builder:
            raise ValueError('judge cần --builder (model đã viết code)')
        rank(builder)
        if model == builder:
            options = [t for t in TIERS if t != builder and rank('sonnet') <= rank(t) <= cap
                       and t not in config.get('avoid', [])]
            higher = [t for t in options if rank(t) > rank(builder)]
            lower = sorted([t for t in options if rank(t) < rank(builder)], key=rank, reverse=True)
            if higher or lower:
                model = (higher or lower)[0]
                reasons.append('judge phải khác model của coder (%s): đổi sang %s' % (builder, model))
            else:
                self_review = True
                reasons.append('không còn model khác trong gói: tự đánh giá theo core/EVAL.md, ghi rõ là self-review')
    if model in config.get('avoid', []):
        reasons.append('cảnh báo: %s nằm trong danh sách tránh dùng' % model)
    return {'role': role, 'model': model, 'risk': risk, 'attempt': attempt,
            'self_review': self_review, 'reasons': reasons, 'measured': False}


def table(config):
    return {role: pick(role, 'R1', None, 1, 'sonnet' if role == 'judge' else None, config)['model'] for role in ROLES}


def write_config(path, plan=None, roles=None, avoid=None):
    path = Path(path)
    data = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
    if plan:
        data['plan'] = plan_name(plan)
    for item in roles or []:
        role, _, model = item.partition('=')
        if role not in ROLES:
            raise ValueError('Vai trò không hợp lệ: %s' % role)
        if model in ('', 'clear'):
            data.get('roles', {}).pop(role, None)
        else:
            rank(model)
            data.setdefault('roles', {})[role] = model
    if avoid is not None:
        for m in avoid:
            rank(m)
        data['avoid'] = avoid
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    os.replace(tmp, path)
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', default='.')
    p.add_argument('--home')
    sub = p.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('pick', help='chọn model cho một nhiệm vụ')
    a.add_argument('role', choices=ROLES)
    a.add_argument('--risk', default='R1', choices=['R0', 'R1', 'R2'])
    a.add_argument('--points', type=int)
    a.add_argument('--attempt', type=int, default=1)
    a.add_argument('--builder', choices=TIERS)
    sub.add_parser('show', help='bảng model theo vai trò với cấu hình hiện tại')
    sub.add_parser('plans', help='các gói có sẵn')
    s = sub.add_parser('set', help='ghi cấu hình')
    s.add_argument('--plan')
    s.add_argument('--role', action='append', metavar='VAI_TRÒ=MODEL', help='ví dụ coder=opus; coder=clear để bỏ')
    s.add_argument('--avoid', nargs='*', choices=TIERS)
    s.add_argument('--scope', choices=['user', 'project'], default='user')
    args = p.parse_args()
    if args.cmd == 'plans':
        out = PLANS
    elif args.cmd == 'set':
        path = config_paths(args.root, args.home)[0 if args.scope == 'user' else 1]
        out = {'path': str(path), 'config': write_config(path, args.plan, args.role, args.avoid)}
    else:
        config = load_config(args.root, args.home)
        if args.cmd == 'show':
            out = {'plan': config['plan'], 'sources': config['sources'], 'models': table(config)}
        else:
            out = pick(args.role, args.risk, args.points, args.attempt, args.builder, config)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    import sys as _sys
    for _s in (_sys.stdout, _sys.stderr):
        if hasattr(_s, 'reconfigure'):
            _s.reconfigure(encoding='utf-8')  # console Windows mặc định cp1258
    try:
        main()
    except ValueError as e:
        raise SystemExit('LỖI: %s' % e)
