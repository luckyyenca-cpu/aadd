"""Verify protected evidence against independently supplied CI pins."""
import hashlib
import json
import re
from pathlib import Path
from verify import REQUIRED
from reports import FORMATS


def verify_record(path, digest, policy, baseline, commit, run):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('Evidence hash mismatch')
    record = json.loads(raw)
    pins = dict(policy_sha256=policy, baseline=baseline, commit=commit, run=run)
    if not all(pins.values()) or any(record.get(k) != v for k,v in pins.items()):
        raise ValueError('Evidence provenance mismatch')
    if (record.get('status') != 'CHECKS_PASS' or record.get('before') != record.get('after')
            or not re.fullmatch('[0-9a-f]{64}', record.get('before',''))):
        raise ValueError('Incomplete or stale evidence')
    checks = record['checks']
    for name in REQUIRED[record['risk']]:
        item = checks[name]
        if item.get('status') != 'PASS' or item.get('exit_code') != 0:
            raise ValueError('Failed check ' + name)
        if name in FORMATS and (item.get('format') != FORMATS[name] or item.get('findings') != 0
                                or not re.fullmatch('[0-9a-f]{64}', item.get('report_sha256',''))):
            raise ValueError('Missing validated report')
    return record

