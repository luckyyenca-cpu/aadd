"""Run approved checks directly; no imported PASS records. Trusted runner required."""
import argparse, hashlib, json, os, sys, pathlib, subprocess
import aadd, verify, route
P=pathlib.Path

def changed_paths(base=None):
    base=os.fsdecode(aadd.git('rev-parse','--verify', (base or 'HEAD')+'^{commit}').strip())
    return sorted({os.fsdecode(x) for x in (aadd.git('diff','--no-renames','--name-only','-z',base)+aadd.git('ls-files','--others','--exclude-standard','-z')).split(b'\0') if x})

def enforce(policy,task,risk,paths,base=None):
    actual=changed_paths(base) if base else changed_paths(); selected=route.route(task,sorted(set(paths+actual)), 'R1' if risk=='R0' and not actual else risk)
    # Never grant R0 for an empty or ambiguous change set.
    effective=selected['risk']; result=verify.verify(policy,effective)
    result.update({'route':selected,'actual_paths':actual,'release_authorized':False,'status':'CHECKS_PASS' if result['status']=='PASS' else 'BLOCKED'})
    return result

def main():
    p=argparse.ArgumentParser(); p.add_argument('--base',help='Trusted baseline commit or ref'); p.add_argument('--policy',required=True); p.add_argument('--policy-sha256',required=True); p.add_argument('--task',required=True); p.add_argument('--risk',choices=verify.REQUIRED,default='R1'); p.add_argument('--path',action='append',default=[]); p.add_argument('--output',required=True); p.add_argument('--execute-approved',action='store_true'); a=p.parse_args()
    if not a.execute_approved: p.error('Review commands and obtain explicit approval')
    raw=P(a.policy).read_bytes(); output=P(a.output).resolve(); digest=hashlib.sha256(raw).hexdigest()
    if digest!=a.policy_sha256: p.error('Policy digest mismatch')
    os.chdir(os.fsdecode(aadd.git('rev-parse','--show-toplevel').strip()))
    if output.is_relative_to(P.cwd()) or output.exists(): p.error('Use new evidence file outside repo')
    result=enforce(json.loads(raw),a.task,a.risk,a.path,a.base); result['policy_sha256']=digest
    with output.open('x',encoding='utf-8') as f: json.dump(result,f,indent=2)
    print(result['status']); return int(result['status']!='CHECKS_PASS')
if __name__=='__main__': sys.exit(main())
