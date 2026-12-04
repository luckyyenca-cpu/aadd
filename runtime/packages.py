"""Offline registry. The trusted operator owns this private directory and its ACL."""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from skill_registry import inspect


def identifier(value):
    if not re.fullmatch(r'[a-z0-9][a-z0-9.-]{0,63}', value):
        raise ValueError('Invalid package identifier or version')
    return value


def registry(store, action, name, version=None, digest=None, source=None, reviewer=None):
    store = Path(store).resolve()
    name = identifier(name)
    if version is not None:
        identifier(version)
    if action == 'stage':
        source = Path(source)
        if source.is_symlink() or store.is_relative_to(source.resolve()):
            raise ValueError('Use a separate candidate directory')
        manifest = inspect(source)
    store.mkdir(mode=0o700, parents=True, exist_ok=True)
    with closing(sqlite3.connect(store / 'registry.sqlite3')) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS revisions (name, version, digest, reviewer, PRIMARY KEY(name,version))')
        db.execute('CREATE TABLE IF NOT EXISTS history (seq INTEGER PRIMARY KEY, name, version)')
        db.execute('BEGIN IMMEDIATE')
        if action == 'stage':
            digest = manifest['digest']
            dest = store / digest
            if not dest.exists():
                with tempfile.TemporaryDirectory(dir=store) as tmp:
                    stage = Path(tmp) / 'tree'
                    for item in manifest['files']:
                        rel = item['path']
                        target = stage / rel
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes((source / rel).read_bytes())
                    if inspect(stage)['digest'] != digest:
                        raise ValueError('Source changed during staging')
                    os.rename(stage, dest)
            if inspect(dest)['digest'] != digest:
                raise ValueError('Corrupt staged revision')
            db.execute('INSERT INTO revisions VALUES (?,?,?,NULL)', (name, version, digest))
            return manifest
        hist = db.execute('SELECT seq,version FROM history WHERE name=? ORDER BY seq DESC', (name,)).fetchall()
        if action in ('current', 'rollback'):
            index = int(action == 'rollback')
            if len(hist) <= index:
                raise ValueError('No such installed revision')
            version = hist[index][1]
        row = db.execute('SELECT digest,reviewer FROM revisions WHERE name=? AND version=?', (name, version)).fetchone()
        if not row or (action not in ('current','rollback') and row[0] != digest):
            raise ValueError('Unknown revision or pin mismatch')
        folder = store / row[0]
        if any(p.name.casefold()=='.git' for p in folder.rglob('.git')) or folder.is_symlink() or inspect(folder)['digest'] != row[0]:
            raise ValueError('Package integrity failure')
        if action == 'approve':
            if not reviewer or not reviewer.strip():
                raise ValueError('Reviewer required')
            db.execute('UPDATE revisions SET reviewer=? WHERE name=? AND version=?', (reviewer, name, version))
        elif not row[1]:
            raise ValueError('Approval required')
        elif action == 'rollback':
            db.execute('DELETE FROM history WHERE seq=?', (hist[0][0],))
        elif action in ('install', 'update'):
            if (action == 'update') != bool(hist) or (hist and hist[0][1] == version):
                raise ValueError('Invalid install/update transition')
            db.execute('INSERT INTO history(name,version) VALUES (?,?)', (name, version))
        elif action != 'current':
            raise ValueError('Unknown operation')
        return dict(name=name, version=version, digest=row[0], reviewer=reviewer or row[1], path=str(folder))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--store', required=True)
    commands = parser.add_subparsers(dest='action', required=True)
    for action in ('stage','approve','install','update','rollback','current'):
        sub = commands.add_parser(action)
        sub.add_argument('name')
        if action not in ('current','rollback'):
            sub.add_argument('version')
            sub.add_argument('source' if action == 'stage' else 'digest')
        if action == 'approve':
            sub.add_argument('--reviewer', required=True)
    print(json.dumps(registry(**vars(parser.parse_args())), indent=2))


if __name__ == '__main__':
    main()

