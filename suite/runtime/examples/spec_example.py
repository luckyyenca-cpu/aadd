"""Ví dụ spec cho modelcheck.py: chia hóa đơn, không được mất hay sinh thêm đồng nào.

Trong dự án thật, import hàm thật thay cho split() bên dưới:
    from src.billing import split
"""


def split(total_cents, people):
    base, rest = divmod(total_cents, people)
    return [base + (1 if i < rest else 0) for i in range(people)]


# Trạng thái: (tổng tiền, số người, các phần đã chia hoặc None)
INIT = [(0, 1, None)]
MAX_TOTAL, MAX_PEOPLE = 50, 6


def set_total(s):
    total, people, _ = s
    return [(t, people, None) for t in range(MAX_TOTAL + 1) if t != total]


def set_people(s):
    total, people, _ = s
    return [(total, p, None) for p in range(1, MAX_PEOPLE + 1) if p != people]


def compute(s):
    total, people, shares = s
    if shares is not None:          # tiền điều kiện: chưa chia
        return []
    return [(total, people, tuple(split(total, people)))]


ACTIONS = {'set-total': set_total, 'set-people': set_people, 'compute': compute}
INVARIANTS = {
    'giữ-đủ-từng-đồng': lambda s: s[2] is None or sum(s[2]) == s[0],
    'chênh-lệch-tối-đa-1': lambda s: s[2] is None or max(s[2]) - min(s[2]) <= 1,
    'đủ-số-người': lambda s: s[2] is None or len(s[2]) == s[1],
}
