"""Read-only inventory. Never execute discovered instructions or print their contents."""
import argparse, hashlib, json, os, re
from pathlib import Path

def inventory(root, home):
    root,home=Path(root).resolve(),Path(home).resolve()
    scopes=[('project',root),('user',home)]+[('ancestor',p) for p in root.parents if p!=home]
    found={}; issues=[]
    for scope,base in scopes:
        candidates=[base/n for n in ('AGENTS.md','CLAUDE.md','GEMINI.md','SKILL.md')]
        for d in ('.claude','.codex','.agents','.aadd','.cursor','.github'):
            folder=base/d
            if folder.is_symlink(): issues.append({'path':str(folder),'reason':'linked directory not traversed'}); continue
            if not folder.is_dir(): continue
            for parent,dirs,files in os.walk(folder,followlinks=False,onerror=lambda e:issues.append({'path':str(e.filename),'reason':'unreadable'})):
                dirs[:]=[x for x in dirs if x not in ('node_modules','.git','__pycache__','cache','sessions','logs') and not (Path(parent)/x).is_symlink()]
                candidates.extend(Path(parent)/f for f in files if Path(f).suffix.lower() in ('.md','.mdc','.json','.toml','.yaml','.yml','.py','.ps1','.sh') and not f.startswith('.env'))
        for p in candidates:
            if p.is_symlink(): issues.append({'path':str(p),'reason':'linked file skipped'}); continue
            if not p.is_file() or str(p) in found: continue
            try:
                if p.stat().st_size>2_000_000: raise ValueError('size limit')
                raw=p.read_bytes(); name=p.parent.name if p.name=='SKILL.md' else p.name
                found[str(p)]={'path':str(p),'scope':scope,'name':name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'activation':'UNKNOWN','kind':'skill' if p.name=='SKILL.md' else 'support/config'}
            except (OSError,ValueError): issues.append({'path':str(p),'reason':'unreadable or oversized'})
    import json
    catalog=json.loads(Path(__file__).with_name('catalog.json').read_text(encoding='utf-8'))
    coverage={}
    for key,spec in catalog.items():
        module=root/'.aadd'/spec['path']
        packaged=Path(__file__).resolve().parents[1]/spec['path']
        if str(module) not in found:
            coverage[key]='MISSING_OR_UNREADABLE'
        elif packaged.is_file() and packaged.resolve()!=module.resolve():
            expected=hashlib.sha256(packaged.read_bytes()).hexdigest()
            coverage[key]='MATCH' if found[str(module)]['sha256']==expected else 'DIFFERENT'
        else:
            coverage[key]='PRESENT'
    groups={}
    for item in found.values():
        if item['kind']=='skill': groups.setdefault(item['sha256'],[]).append(item['path'])
    names={}
    for item in found.values():
        if item['kind']=='skill': names.setdefault(item['name'].casefold(),[]).append(item)
    conflicts={k:[i['path'] for i in v] for k,v in names.items() if len({i['sha256'] for i in v})>1}
    return {'module_coverage':coverage,'same_name_different_content':conflicts,'items':list(found.values()),'exact_duplicate_candidates':[v for v in groups.values() if len(v)>1],'limitations':issues,'status':'REVIEW_REQUIRED','note':'Identical bytes do not prove simultaneous activation. Semantic conflicts require review. Custom roots and platform precedence must be checked separately.'}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--root',default='.'); p.add_argument('--home',default=str(Path.home())); a=p.parse_args(); print(json.dumps(inventory(a.root,a.home),ensure_ascii=False,indent=2))
if __name__=='__main__':
    import sys as _sys
    for _s in (_sys.stdout, _sys.stderr):
        if hasattr(_s, 'reconfigure'):
            _s.reconfigure(encoding='utf-8')  # console Windows mặc định cp1258
    main()
