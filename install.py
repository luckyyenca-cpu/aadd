"""Xem trước, cài/nâng cấp AADD (từ RC5 hoặc Final Candidate) và khôi phục từ backup.

Cài cho một dự án: python install.py ĐƯỜNG_DẪN_DỰ_ÁN [--apply]
Cài cho mọi dự án (cấp người dùng): python install.py ~ --apply --no-codex [--with-suite]
"""
from contextlib import contextmanager, nullcontext
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

SOURCE = Path(__file__).resolve().parent
MAPPING = [('claude/agents','.claude/agents'),('claude/skills/aadd-v5','.claude/skills/aadd-v5'),('claude/skills/aadd-v6','.claude/skills/aadd-v6'),
           ('codex/skills/aadd-v5','.agents/skills/aadd-v5'),('runtime','.aadd/runtime'),('modules','.aadd/modules')]
SUITE = [('suite/skill','.claude/skills/aadd-verify'),('suite/runtime','.aadd/suite')]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def target(root, rel):
    p = root / rel
    if not p.resolve().is_relative_to(root) or Path(rel).is_absolute() or '..' in Path(rel).parts:
        raise ValueError('Unsafe destination')
    for part in [p,*p.parents]:
        if part == root:
            break
        if part.is_symlink() or (part.exists() and getattr(part.lstat(),'st_file_attributes',0) & 1024):
            raise ValueError('Linked destination')
    return p


def current(p):
    return digest(p.read_bytes()) if p.exists() else None


def write(p, data):
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp,p)
    finally:
        tmp.unlink(missing_ok=True)


@contextmanager
def exclusive(root):
    lock = Path(root).resolve()/'.aadd-installer.lock'
    try:
        f = lock.open('x', encoding='utf-8')
    except FileExistsError:
        raise ValueError('Một phiên cài khác đang chạy hoặc bị ngắt giữa chừng. Kiểm tra PID trong %s; nếu tiến trình đã dừng thì xóa file này rồi chạy lại.' % lock)
    with f:
        f.write(str(os.getpid()))
    try:
        yield
    finally:
        lock.unlink()


def restore(root, backup):
    with exclusive(root):
        _restore(root, backup)


def _restore(root, backup):
    root, backup = Path(root).resolve(), Path(backup).resolve()
    journal = json.loads((backup/'journal.json').read_text(encoding='utf-8'))
    if journal['root'] != str(root):
        raise ValueError('Backup belongs to another project')
    changes = []
    for rel, old, new in journal['files']:
        p = target(root,rel)
        prior = target(backup/'old',rel)
        if current(p) not in (old,new) or current(prior) != old:
            raise ValueError('Project or backup diverged: '+rel)
        if current(p) == new:
            changes.append((p,prior,old))
    for p,prior,old in reversed(changes):
        if old is None:
            p.unlink()
        else:
            write(p,prior.read_bytes())


def install(root, apply=False, upgrade=False, codex=True, backup_dir=None, suite=False):
    with exclusive(root) if apply else nullcontext():
        return _install(root,apply,upgrade,codex,backup_dir,suite)


def _install(root, apply, upgrade, codex=True, backup_dir=None, suite=False):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError('Project must exist')
    baseline = json.loads((SOURCE/'baseline-hashes.json').read_text(encoding='utf-8'))['files']
    plan = []
    for origin,dest in MAPPING + (SUITE if suite else []):
        if not codex and origin.startswith('codex/'):
            continue
        for f in sorted((SOURCE/origin).rglob('*')):
            if not f.is_file() or '__pycache__' in f.parts:
                continue
            rel = (Path(dest)/f.relative_to(SOURCE/origin)).as_posix()
            p = target(root,rel)
            old, new = current(p), digest(f.read_bytes())
            if old == new:
                continue
            if old and (not upgrade or old not in baseline.get(rel, [])):
                raise ValueError('Xung đột: '+rel+' đã bị sửa hoặc không phải file AADD. Giữ nguyên, đối chiếu thủ công'+('' if upgrade else ', hoặc thêm --upgrade nếu đây là bản AADD cũ'))
            print('REPLACE' if old else 'COPY',rel)
            plan.append((rel,old,new,f))
    if not apply or not plan:
        return
    if backup_dir is None:
        backup_dir = Path.home()/'.aadd'/'backups'
    backup_dir = Path(backup_dir).resolve()
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix='aadd-backup-', dir=backup_dir)).resolve()
    if backup.is_relative_to(root) and not backup.is_relative_to(root/'.aadd'/'backups'):
        raise ValueError('Chọn thư mục backup ngoài dự án (--backup-dir)')
    print('BACKUP',backup,flush=True)
    for rel,old,new,f in plan:
        if old:
            data = target(root,rel).read_bytes()
            if digest(data) != old:
                raise ValueError('Project changed')
            write(backup/'old'/rel,data)
    write(backup/'journal.json',json.dumps(dict(root=str(root),files=[x[:3] for x in plan])).encode())
    try:
        for rel,old,new,f in plan:
            p = target(root,rel)
            if current(p) != old:
                raise ValueError('Concurrent edit')
            write(p,f.read_bytes())
    except Exception:
        _restore(root,backup)
        raise
    return backup


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('project')
    p.add_argument('--apply',action='store_true')
    p.add_argument('--upgrade',action='store_true')
    p.add_argument('--restore',metavar='BACKUP')
    p.add_argument('--no-codex',action='store_true',help='không cài adapter Codex')
    p.add_argument('--with-suite',action='store_true',help='cài thêm phân hệ Verification & Evidence Suite (skill aadd-verify)')
    p.add_argument('--backup-dir',help='nơi lưu backup (mặc định ~/.aadd/backups)')
    a=p.parse_args()
    if a.restore:
        if not a.apply:
            p.error('--restore requires --apply')
        try:
            restore(a.project,a.restore)
        except (ValueError,OSError) as e:
            p.exit(2,'LỖI: %s\n' % e)
    else:
        try:
            install(a.project,a.apply,a.upgrade,not a.no_codex,a.backup_dir,a.with_suite)
        except (ValueError,OSError) as e:
            p.exit(2,'LỖI: %s\n' % e)
