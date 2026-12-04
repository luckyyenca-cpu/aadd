"""Local, read-only candidate registry. No downloads or execution."""
import stat
import argparse, hashlib, json, os, re
from pathlib import Path

def linked(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 1024)

def fail(error):
    raise error

def inspect(root):
    root=Path(root)
    if linked(root): raise ValueError("Linked root rejected")
    root=root.resolve(strict=True)
    if not root.is_dir(): raise ValueError('Expected directory')
    files=[]; total=0
    for base,dirs,names in os.walk(root,followlinks=False,onerror=fail):
        entries = dirs+names
        if len(entries)>2000 or len({x.casefold() for x in entries}) != len(entries):
            raise ValueError('Oversized directory or name collision')
        for n in sorted(entries):
            p=Path(base)/n
            if (n.endswith((' ','.')) or re.search(r'[<>:"|?*\\\x00-\x1f]',n)
                    or re.fullmatch(r'(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?', n, re.I)):
                raise ValueError('Nonportable path')
            if linked(p) or not p.resolve().is_relative_to(root): raise ValueError('Linked path rejected')
        dirs[:]=sorted(d for d in dirs if d!='.git')
        for n in sorted(names):
            p=Path(base)/n
            if not p.is_file(): raise ValueError('Nonregular file')
            size=p.stat().st_size; total+=size
            if total>20_000_000 or len(files)>=2000: raise ValueError('Candidate exceeds review limits')
            rel=p.relative_to(root).as_posix(); raw=p.read_bytes()
            flags=[]
            if p.suffix.lower() in {'.py','.sh','.ps1','.js','.exe','.dll','.bat','.cmd','.mjs','.ts'}: flags.append('executable_review')
            if re.search(r'hook|settings|config|mcp|workflow',rel,re.I): flags.append('configuration_review')
            files.append({'path':rel,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':size,'flags':flags})
    if not any(f['path']=='SKILL.md' for f in files): raise ValueError('Root SKILL.md required')
    files.sort(key=lambda f:f['path'])
    digest=hashlib.sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return {'digest':digest,'files':files,'status':'REVIEW_REQUIRED','license_candidates':[f['path'] for f in files if Path(f['path']).name.lower().startswith(('license','copying'))]}

def compare(root,manifest):
    current=inspect(root)
    return {'status':'UNCHANGED' if current['digest']==manifest['digest'] else 'CHANGED','digest':current['digest'],'authorized':False}

def main():
    p=argparse.ArgumentParser(); p.add_argument('candidate'); p.add_argument('--compare'); a=p.parse_args()
    result=compare(a.candidate,json.loads(Path(a.compare).read_text(encoding='utf-8'))) if a.compare else inspect(a.candidate)
    print(json.dumps(result,indent=2)); return int(result['status']=='CHANGED')
if __name__=='__main__': raise SystemExit(main())
