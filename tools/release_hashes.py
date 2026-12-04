"""Thêm hash của một bản phát hành vào baseline-hashes.json để `install.py --upgrade` nhận ra file gốc của bản đó.

  python tools/release_hashes.py 5.2 ĐƯỜNG_DẪN_BẢN_5.2_ĐÃ_GIẢI_NÉN
  python tools/release_hashes.py 5.5 .        # bản hiện tại, chạy ngay trước khi đóng gói

Chỉ ghi baseline-hashes.json của thư mục này. Không cài gì.
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import install  # noqa: E402


def release_files(src):
    src = Path(src).resolve()
    out = {}
    for origin, dest in install.MAPPING + install.SUITE:
        base = src / origin
        if not base.is_dir():
            continue
        for f in sorted(base.rglob('*')):
            if f.is_file() and '__pycache__' not in f.parts:
                out[(Path(dest) / f.relative_to(base)).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out


def add(version, src, baseline=HERE / 'baseline-hashes.json'):
    data = json.loads(baseline.read_text(encoding='utf-8'))
    files = data['files']
    added = 0
    for rel, h in release_files(src).items():
        known = files.setdefault(rel, [])
        if h not in known:
            known.append(h)
            added += 1
    data['releases'] = sorted(set(data.get('releases', [])) | {version}, key=lambda v: [int(x) if x.isdigit() else x for x in v.split('.')])
    baseline.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')
    return added


if __name__ == '__main__':
    print('thêm %d hash' % add(sys.argv[1], sys.argv[2]))
