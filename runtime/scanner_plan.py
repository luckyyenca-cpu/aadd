"""Read-only local stack detection. Suggestions are not approvals or scan results.

Manifests are found by a bounded search (depth <= MAX_DEPTH, skipping vendored and build folders),
so app folders such as `phan-mem/` are found without configuration. Projects can also declare
app folders with --app-dir (repeatable) or in .aadd/config.json as {"app_dirs": ["phan-mem"]}.
"""
import argparse
import json
import shutil
from pathlib import Path

MAX_DEPTH = 3
SKIP = {'node_modules', '.git', 'vendor', 'dist', 'build', '.venv', 'venv', '__pycache__', '.next', 'target', '.aadd', '.claude', '.agents'}
MANIFESTS = ('package-lock.json', 'requirements.txt', 'go.mod')


def declared_dirs(root):
    cfg = root / '.aadd/config.json'
    try:
        return list(json.loads(cfg.read_text(encoding='utf-8')).get('app_dirs', [])) if cfg.is_file() else []
    except (ValueError, AttributeError):
        return []


def app_folders(root, extra=()):
    found = {}

    def visit(folder, depth):
        if any((folder / m).is_file() for m in MANIFESTS):
            found[folder.resolve()] = folder
        if depth >= MAX_DEPTH:
            return
        try:
            children = sorted(p for p in folder.iterdir() if p.is_dir() and not p.is_symlink())
        except OSError:
            return
        for child in children:
            if child.name not in SKIP and not child.name.startswith('.'):
                visit(child, depth + 1)

    visit(root, 0)
    for rel in list(extra) + declared_dirs(root):
        folder = (root / rel)
        if folder.is_dir() and folder.resolve().is_relative_to(root.resolve()):
            visit(folder, MAX_DEPTH)
    return sorted(found.values(), key=lambda p: (len(p.relative_to(root).parts), str(p)))


def plan(root, app_dirs=()):
    root = Path(root)
    out = []

    def add(kind, tool, argv, reason, folder='.'):
        out.append(dict(check=kind, tool=tool, available=bool(shutil.which(tool)), argv=argv, reason=reason, folder=folder, status='NOT_RUN'))
    add('secret_history', 'gitleaks', ['gitleaks', 'git', '--redact', '--exit-code', '1'], 'Git history')
    add('secret_tree', 'gitleaks', ['gitleaks', 'dir', '--redact', '--exit-code', '1', '.'], 'Working tree')
    add('sast', 'semgrep', ['semgrep', 'scan', '--config', '.aadd/semgrep.yml', '--error', '--metrics', 'off'], 'Requires reviewed local rules')
    add('config', 'trivy', ['trivy', 'config', '--exit-code', '1', '.'], 'Review configuration and database/network prerequisites')
    for folder in app_folders(root, app_dirs):
        rel = folder.relative_to(root).as_posix() or '.'
        if (folder / 'package-lock.json').is_file():
            add('dependency', 'npm', ['npm', '--prefix', rel, 'audit', '--audit-level=high'], 'npm lockfile; network disclosure requires approval', rel)
        if (folder / 'requirements.txt').is_file():
            add('dependency', 'pip-audit', ['pip-audit', '-r', (Path(rel) / 'requirements.txt').as_posix()], 'Python requirements; network disclosure requires approval', rel)
        if (folder / 'go.mod').is_file():
            add('dependency', 'govulncheck', ['govulncheck', '-C', rel, './...'], 'Go module; verify tool version and network policy', rel)
    return out


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--root', default='.')
    p.add_argument('--app-dir', action='append', default=[], help='thư mục ứng dụng khai báo thêm (lặp lại được)')
    a = p.parse_args()
    print(json.dumps(plan(a.root, a.app_dir), indent=2))
