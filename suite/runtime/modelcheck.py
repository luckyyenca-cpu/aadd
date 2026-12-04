"""Bộ kiểm mô hình trạng thái nhỏ (formal verification chọn lọc), Python thuần.

Viết một file spec gọi các hàm thật của dự án:

    INIT = [trạng_thái_đầu]                      # các trạng thái băm được (tuple, frozenset, ...)
    ACTIONS = {'tên': hàm(state) -> list trạng thái kế tiếp, hoặc [] khi tiền điều kiện sai}
    INVARIANTS = {'tên': hàm(state) -> bool}     # điều luôn đúng
    GOAL = hàm(state) -> bool                    # tùy chọn: liveness, mọi trạng thái kết thúc phải đạt
    MAX_STATES = 100000                          # tùy chọn: giới hạn

    python modelcheck.py spec.py

Duyệt BFS mọi trạng thái đến được. Hết không gian trong giới hạn -> 'exhaustive'.
Chạm giới hạn -> 'bounded' (không phải chứng minh; liveness khi đó không được kết luận).
Vi phạm in ra chuỗi bước ngắn nhất dẫn tới nó.
"""
import argparse
import importlib.util
import json
import sys
from collections import deque
from pathlib import Path


def explore(init, actions, invariants, goal=None, max_states=100000):
    parent = {}
    queue = deque()
    for s in init:
        if s not in parent:
            parent[s] = None
            queue.append(s)

    def trace(state):
        steps = []
        while parent[state] is not None:
            prev, action = parent[state]
            steps.append(action)
            state = prev
        return list(reversed(steps))

    violations, deadlocks, bounded = [], [], False
    while queue:
        state = queue.popleft()
        for name, inv in invariants.items():
            if not inv(state):
                violations.append({'property': name, 'kind': 'invariant', 'steps': trace(state), 'state': repr(state)})
        if violations:
            break
        successors = 0
        for name, act in actions.items():
            for nxt in act(state) or []:
                successors += 1
                if nxt in parent:
                    continue
                if len(parent) >= max_states:
                    bounded = True
                    continue
                parent[nxt] = (state, name)
                queue.append(nxt)
        if successors == 0 and goal is not None and not goal(state):
            deadlocks.append({'property': 'goal', 'kind': 'liveness', 'steps': trace(state), 'state': repr(state)})
    level = 'bounded' if bounded else 'exhaustive'
    if goal is not None and not violations:
        if bounded:
            violations_live = []
            note = 'liveness không kết luận ở mức bounded'
        else:
            violations_live = deadlocks[:1]
            note = ''
    else:
        violations_live, note = [], ''
    found = violations or violations_live
    return {'status': 'FAIL' if found else 'PASS', 'level': level, 'states': len(parent),
            'violation': (found[0] if found else None), 'note': note}


def load_spec(path):
    path = Path(path).resolve()
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location('aadd_spec', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('spec')
    p.add_argument('--max-states', type=int)
    a = p.parse_args()
    m = load_spec(a.spec)
    out = explore(list(m.INIT), m.ACTIONS, m.INVARIANTS, getattr(m, 'GOAL', None),
                  a.max_states or getattr(m, 'MAX_STATES', 100000))
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return int(out['status'] != 'PASS')


if __name__ == '__main__':
    import sys as _sys
    for _s in (_sys.stdout, _sys.stderr):
        if hasattr(_s, 'reconfigure'):
            _s.reconfigure(encoding='utf-8')  # console Windows mặc định cp1258
    raise SystemExit(main())
