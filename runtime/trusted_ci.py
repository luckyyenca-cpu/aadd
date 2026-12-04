"""Run from a protected tool installation against a disposable clean checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import aadd
import enforce


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('policy','policy-sha256','base','commit','run','output','task','risk'):
        p.add_argument('--'+key, required=True)
    p.add_argument('--execute-approved', action='store_true')
    args = p.parse_args()
    repo = Path(os.fsdecode(aadd.git('rev-parse','--show-toplevel').strip())).resolve()
    policy, output = Path(args.policy).resolve(), Path(args.output).resolve()
    if any(x.is_relative_to(repo) for x in (Path(__file__).resolve(), policy, output)):
        p.error('Protected runtime, policy and output must be outside checkout')
    os.chdir(repo)
    raw = policy.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if not args.execute_approved or digest != args.policy_sha256 or output.exists():
        p.error('Approval, fresh output and matching policy pin required')
    for sha in (args.base,args.commit):
        if not re.fullmatch('[0-9a-f]{40}|[0-9a-f]{64}', sha):
            p.error('Full immutable commit IDs required')
    if aadd.git('rev-parse','HEAD').decode().strip() != args.commit or aadd.git('status','--porcelain','--ignored'):
        p.error('Clean exact checkout required')
    aadd.git('merge-base','--is-ancestor',args.base,args.commit)
    spec = json.loads(raw)
    tool_pins = {}
    for name, check in spec['checks'].items():
        exe = Path(check['argv'][0])
        if not exe.is_absolute() or exe.resolve().is_relative_to(repo) or not exe.is_file():
            p.error('Use an absolute protected executable path for '+name)
        pin = hashlib.sha256(exe.read_bytes()).hexdigest()
        if pin != check.get('executable_sha256'):
            p.error('Executable digest mismatch for '+name)
        tool_pins[name] = pin
    result = enforce.enforce(spec, args.task,args.risk,[],args.base)
    result['executable_pins'] = tool_pins
    result.update(policy_sha256=digest, baseline=args.base, commit=args.commit, run=args.run, task=args.task)
    if aadd.git('rev-parse','HEAD').decode().strip() != args.commit:
        result['status'] = 'BLOCKED'
    data = json.dumps(result,sort_keys=True).encode()
    with output.open('xb') as f:
        f.write(data)
    print(result['status'],hashlib.sha256(data).hexdigest())
    return int(result['status'] != 'CHECKS_PASS')


if __name__ == '__main__':
    raise SystemExit(main())

