"""Execute explicitly approved local checks; no shell, no automatic install."""
import argparse, json, os, pathlib, subprocess, sys, hashlib, datetime, shutil
import tempfile
from reports import FORMATS, validate
import aadd
P=pathlib.Path
REQUIRED={'R0':{'test'},'R1':{'test','secret_history','secret_tree','sast','dependency','config'},'R2':{'test','secret_history','secret_tree','sast','dependency','config','negative_test','regression'}}
def verify(policy, risk):
    checks=policy['checks']; required=REQUIRED[risk]; results={}
    before=aadd.fingerprint()
    if risk not in REQUIRED: raise ValueError('Invalid risk')
    for name in sorted(required):
        spec=checks.get(name,{}); argv=spec.get('argv'); timeout=spec.get('timeout',300)
        if not isinstance(argv,list) or not argv or not all(isinstance(x,str) and x for x in argv) or type(timeout) is not int or not 1<=timeout<=1800:
            results[name]={'status':'NOT_RUN'}; continue
        if not shutil.which(argv[0]) or (os.name=='nt' and pathlib.Path(shutil.which(argv[0])).suffix.lower() in ('.bat','.cmd')): results[name]={'status':'NOT_RUN'}; continue
        try:
            fmt = FORMATS.get(name)
            if fmt and spec.get('report') != fmt:
                results[name] = {'status':'NOT_RUN','reason':'report format required'}
                continue
            with tempfile.TemporaryFile() as output:
                r = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=output if fmt else subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, timeout=timeout, shell=False)
                entry = {'status':'PASS' if r.returncode == 0 else 'FAIL','exit_code':r.returncode}
                if fmt:
                    if output.tell() > 16_000_000:
                        raise ValueError('Oversized report')
                    output.seek(0)
                    raw = output.read()
                    count = validate(fmt, raw)
                    entry.update(format=fmt, findings=count, report_sha256=hashlib.sha256(raw).hexdigest())
                    if count:
                        entry['status'] = 'FAIL'
                results[name] = entry
        except (OSError,ValueError,subprocess.TimeoutExpired): results[name]={'status':'NOT_RUN'}
    after=aadd.fingerprint()
    return {'status':'PASS' if before==after and all(v['status']=='PASS' for v in results.values()) else 'BLOCKED','risk':risk,'before':before,'after':after,'checks':results,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
def main():
    p=argparse.ArgumentParser(); p.add_argument('--policy',required=True); p.add_argument('--risk',choices=REQUIRED,required=True); p.add_argument('--output',required=True); p.add_argument('--policy-sha256',required=True); p.add_argument('--execute-approved',action='store_true'); a=p.parse_args()
    if not a.execute_approved: p.error('Explicit approval required; inspect policy commands first')
    policy=P(a.policy).resolve(); output=P(a.output).resolve(); raw=policy.read_bytes(); os.chdir(os.fsdecode(aadd.git('rev-parse','--show-toplevel').strip()))
    if output.is_relative_to(P.cwd()): p.error('Evidence must be outside working tree')
    if hashlib.sha256(raw).hexdigest()!=a.policy_sha256: p.error('Policy digest mismatch')
    if output.exists(): p.error('Evidence already exists')
    result=verify(json.loads(raw),a.risk); result['policy_sha256']=hashlib.sha256(raw).hexdigest()
    with output.open('x',encoding='utf-8') as f: json.dump(result,f,indent=2)
    print(result['status']); return int(result['status']!='PASS')
if __name__=='__main__': sys.exit(main())
