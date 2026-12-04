"""Local advisory gate; trusted CI must protect policy and evidence."""
import argparse, hashlib, json, os, pathlib, shutil, subprocess, sys, sqlite3, re
from contextlib import contextmanager
P=pathlib.Path

def git(*args):
    return subprocess.check_output(['git',*args])

def fingerprint():
    h=hashlib.sha256(git('rev-parse','HEAD')+git('ls-files','--stage','-z'))
    for raw in sorted(set(git('ls-files','-z','--cached','--others','--exclude-standard').split(b'\0'))-{b''}):
        p=P(os.fsdecode(raw)); h.update(raw+b'\0')
        if p.is_symlink(): h.update(b'L'+os.fsencode(os.readlink(p)))
        elif p.is_file():
            h.update(b'F'+str(p.stat().st_mode).encode()+b':'+str(p.stat().st_size).encode()+b':');
            with p.open('rb') as f:
                for chunk in iter(lambda:f.read(1048576),b''): h.update(chunk)
        elif p.is_dir(): raise ValueError('Submodule/directory requires separate verification')
        else: h.update(b'MISSING')
        h.update(b'\0')
    return h.hexdigest()

@contextmanager
def db():
    path=P(os.fsdecode(git('rev-parse','--git-common-dir').strip()))/'aadd-local.sqlite'
    c=sqlite3.connect(path)
    try:
        with c:
            c.execute('CREATE TABLE IF NOT EXISTS locks(path TEXT PRIMARY KEY, owner TEXT NOT NULL)')
            yield c
    finally: c.close()

def lock(owner,paths):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        existing=c.execute('SELECT path,owner FROM locks').fetchall()
        for p in paths:
            if not p or p.startswith('/') or '\\' in p or ':' in p or any(x in ('','.','..') for x in p.split('/')): raise ValueError('Use canonical repo-relative paths')
            for q,o in existing:
                a,b=p.casefold(),q.casefold()
                if o!=owner and (a==b or a.startswith(b+'/') or b.startswith(a+'/')): raise ValueError('Scope conflict: '+q)
        for p in paths: c.execute('INSERT OR IGNORE INTO locks VALUES (?,?)',(p,owner))

def scan(tool):
    commands={'gitleaks':['gitleaks','git','--redact','--no-banner','--exit-code','1'], 'semgrep':['semgrep','scan','--config','.aadd/semgrep.yml','--error','--metrics','off','--disable-version-check']}
    cmd=commands[tool]
    if not shutil.which(cmd[0]) or (tool=='semgrep' and not P('.aadd/semgrep.yml').is_file()): return 'NOT_RUN'
    try:
        r=subprocess.run(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=300,env={**os.environ,'SEMGREP_SEND_METRICS':'off'})
        return 'PASS' if r.returncode==0 else 'FAIL'
    except (OSError,subprocess.TimeoutExpired): return 'NOT_RUN'

def gate(e,fp):
    errors=[]
    risk=e.get('risk'); required={'R0':['test','review'],'R1':['test','review','gitleaks','semgrep','dependency','config'],'R2':['test','review','gitleaks','semgrep','dependency','config','threat_model','negative_test','independent_review','rollback','privacy']}
    if risk not in required: return ['Invalid risk']
    if e.get('fingerprint')!=fp: errors.append('Stale evidence')
    for k in required[risk]:
        v=e.get('checks',{}).get(k,{})
        if v.get('status')!='PASS' or not v.get('reference'): errors.append('Missing/failed '+k)
    if e.get('approval',{}).get('fingerprint')!=fp or not e.get('approval',{}).get('reference'): errors.append('Missing release approval reference')
    for f in e.get('findings',[]):
        if f.get('status')!='resolved' and (f.get('severity') in ('critical','high') or not f.get('acceptance')): errors.append('Open finding '+str(f.get('id')))
    return errors

def main():
    p=argparse.ArgumentParser(); s=p.add_subparsers(dest='cmd',required=True)
    s.add_parser('fingerprint'); s.add_parser('doctor'); s.add_parser('locks')
    a=s.add_parser('lock'); a.add_argument('owner'); a.add_argument('paths',nargs='+')
    a=s.add_parser('unlock'); a.add_argument('owner')
    a=s.add_parser('scan'); a.add_argument('tool',choices=['gitleaks','semgrep'])
    a=s.add_parser('gate'); a.add_argument('evidence')
    args=p.parse_args(); os.chdir(os.fsdecode(git('rev-parse','--show-toplevel').strip()))
    if args.cmd=='fingerprint': print(fingerprint())
    elif args.cmd=='doctor': print(json.dumps({x:bool(shutil.which(x)) for x in ['git','gitleaks','semgrep','claude','codex','rtk']}))
    elif args.cmd=='lock': lock(args.owner,args.paths)
    elif args.cmd=='unlock':
        with db() as c: c.execute('DELETE FROM locks WHERE owner=?',(args.owner,))
    elif args.cmd=='locks':
        with db() as c: print(json.dumps(c.execute('SELECT * FROM locks').fetchall()))
    elif args.cmd=='scan':
        result=scan(args.tool); print(result); return 0 if result=='PASS' else 1
    elif args.cmd=='gate':
        errors=gate(json.loads(P(args.evidence).read_text(encoding='utf-8')),fingerprint()); print(json.dumps({'status':'BLOCKED' if errors else 'ADVISORY_ONLY','errors':errors})); return 1
    return 0
if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e: print('BLOCKED: '+type(e).__name__,file=sys.stderr); sys.exit(2)
