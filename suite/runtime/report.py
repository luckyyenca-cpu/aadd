"""Báo cáo HTML tự động cho một sprint, dựng từ file bằng chứng (không từ trí nhớ của model).

python report.py sprint 3   ->  docs/aadd/sprints/sprint-3/REPORT.html

Không gọi mạng, không chạy test. Mỗi số trong báo cáo đến từ một file trong docs/aadd.
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gate  # noqa: E402
import ledger  # noqa: E402
from eval import check_judge  # noqa: E402

CSS = """
:root{--bg:#fbfaf7;--fg:#1d1d1b;--mut:#6b6a66;--line:#e3e0d8;--ok:#1f7a4d;--bad:#b3261e;--warn:#a15c00;--card:#fff}
@media (prefers-color-scheme:dark){:root{--bg:#161614;--fg:#ecebe6;--mut:#a3a19a;--line:#33322e;--ok:#5cc58f;--bad:#ff8a80;--warn:#ffb74d;--card:#1f1f1c}}
body{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;padding:24px 16px}
main{max-width:1000px;margin:auto}h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:28px 0 8px}
.mut{color:var(--mut)}table{border-collapse:collapse;width:100%;background:var(--card)}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th{font-weight:600}
.ok{color:var(--ok);font-weight:600}.bad{color:var(--bad);font-weight:600}.warn{color:var(--warn);font-weight:600}
.wrap{overflow-x:auto}img{max-width:220px;border:1px solid var(--line);margin:4px}code{font-size:13px}
"""


def esc(x):
    return html.escape(str(x))


def badge(state):
    cls = {'PASS': 'ok', 'Done': 'ok', 'holds': 'ok', 'fixed': 'ok', 'BLOCKED': 'bad', 'needs-work': 'bad',
           'FAIL': 'bad', 'self-review': 'warn', 'NOT_RUN': 'warn', 'PASS_WITH_GAPS': 'warn'}.get(state, '')
    return '<span class="%s">%s</span>' % (cls, esc(state))


def sprint_rows(text):
    rows = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) >= 4 and re.fullmatch(r'[A-Z]+-\d+', cells[0]):
            rows.append(cells)
    return rows


def build(root, n):
    root = Path(root)
    sdir = root / 'docs/aadd/sprints' / ('sprint-%s' % n)
    sprint = (sdir / 'SPRINT.md').read_text(encoding='utf-8')
    goal = re.search(r'(?im)^Mục tiêu sprint\s*:\s*(.+)$', sprint)
    rows = sprint_rows(sprint)
    story_html, totals = [], {'done': 0, 'pass': 0, 'gaps': 0, 'blocked': 0}
    shots = []
    for cells in rows:
        ident, title = cells[0], cells[1]
        status = next((c for c in cells if re.match(r'(Done|Todo|In progress|Review|Blocked|Backlog)', c)), '?')
        g = gate.story(root, ident)
        judges = sorted((root / 'docs/aadd/stories' / ident).glob('judge-*.md'))
        jinfo = []
        for j in judges:
            r = check_judge(j.read_text(encoding='utf-8'))
            jinfo.append('%s: %s%s, %d nghi vấn, %d broken' % (j.stem, r['verdict'], ' (self-review)' if r['self_review'] else '', r['suspicions'], r['broken']))
        uic = root / 'docs/aadd/stories' / ident / 'ui-check.json'
        if uic.is_file():
            data = json.loads(uic.read_text(encoding='utf-8'))
            for d in data.get('details', [])[:5]:
                shot = Path(d.get('screenshot', ''))
                if shot.is_file() or (root / shot).is_file():
                    shots.append((ident, d['viewport'], (root / shot).resolve().as_uri()))
        totals['done'] += status.startswith('Done')
        totals['pass'] += g['status'] == 'PASS'
        totals['gaps'] += g['status'] == 'PASS_WITH_GAPS'
        totals['blocked'] += g['status'] == 'BLOCKED'
        blocked = '; '.join(c['check'] + ': ' + c['detail'] for c in g['checks'] if c['state'] == 'blocked')
        gaps = '; '.join(c['check'] + ': ' + c['detail'] for c in g['checks'] if c['state'] == 'gap')
        story_html.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td class="mut">%s</td><td class="warn">%s</td></tr>' % (
            esc(ident), esc(title), badge(status.split()[0]), badge(g['status']), esc('; '.join(jinfo) or 'chưa có judge'), esc(blocked), esc(gaps)))
    led = ledger.status(root)
    led_html = ''.join('<tr><td><code>%s</code></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
        esc(x['id']), esc(x['kind']), esc(x['level']), badge('PASS' if x['ok'] else 'FAIL'), esc(', '.join(x['problems']) or 'ổn')) for x in led)
    review = sdir / 'REVIEW.md'
    decisions = root / 'docs/aadd/DECISIONS.md'
    dec_lines = [l for l in decisions.read_text(encoding='utf-8').splitlines() if l.startswith('|') and not set(l) <= set('|- ')][-15:] if decisions.is_file() else []
    page = ['<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
            '<title>Báo cáo sprint %s</title><style>%s</style></head><body><main>' % (esc(n), CSS),
            '<h1>Sprint %s</h1><p class="mut">%s</p>' % (esc(n), esc(goal.group(1) if goal else '')),
            '<p>%d/%d story Done · %d qua cổng bằng chứng · %d qua nhưng còn khoảng trống · %d bị chặn. Cổng PASS không phải phê duyệt phát hành; khoảng trống chỉ được chấp nhận khi người dùng ghi vào DECISIONS.md.</p>' % (
                totals['done'], len(rows), totals['pass'], totals['gaps'], totals['blocked']),
            '<h2>Story</h2><div class="wrap"><table><tr><th>ID</th><th>Story</th><th>Trạng thái</th><th>Cổng</th><th>Judge</th><th>Bị chặn</th><th>Khoảng trống (miễn / chưa xác minh)</th></tr>%s</table></div>' % ''.join(story_html)]
    if led:
        page.append('<h2>Verification ledger</h2><div class="wrap"><table><tr><th>ID</th><th>Loại</th><th>Mức</th><th>Kết quả</th><th>Vấn đề</th></tr>%s</table></div>' % led_html)
    if shots:
        page.append('<h2>Ảnh giao diện</h2><p>%s</p>' % ''.join('<img src="%s" alt="%s %s">' % (esc(u), esc(i), esc(v)) for i, v, u in shots))
    if dec_lines:
        page.append('<h2>Quyết định gần nhất</h2><pre class="mut">%s</pre>' % esc('\n'.join(dec_lines)))
    if review.is_file():
        page.append('<h2>Sprint review</h2><pre>%s</pre>' % esc(review.read_text(encoding='utf-8')[:6000]))
    page.append('</main></body></html>')
    out = sdir / 'REPORT.html'
    out.write_text('\n'.join(page), encoding='utf-8')
    return {'report': str(out), 'stories': len(rows), **totals}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', default='.')
    sub = p.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('sprint')
    s.add_argument('n')
    a = p.parse_args()
    print(json.dumps(build(a.root, a.n), ensure_ascii=False))


if __name__ == '__main__':
    import sys as _sys
    for _s in (_sys.stdout, _sys.stderr):
        if hasattr(_s, 'reconfigure'):
            _s.reconfigure(encoding='utf-8')  # console Windows mặc định cp1258
    main()
