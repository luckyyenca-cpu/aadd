"""Paired routing benchmark; no provider calls or downloads."""
import argparse
import hashlib
import json
from local_bpe import tokenizer
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'runtime'))
from route import CAT, route

CASES = [('Chỉnh tài liệu',['README.md'],'R0'),('Fix validation',['src/parse.py'],'R1'),
         ('Sửa phân quyền',['src/auth.py'],'R2'),('Discover external skill',['skills/index.json'],'R1'),
         ('database migration',['migrations/schema.sql'],'R2'),('tune latency',['src/cache.go'],'R1')]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tokenizer',type=Path,help='Approved local Hugging Face tokenizer.json; requires installed tokenizers')
    args=p.parse_args()
    training=(ROOT/'core/ADVANCED.md').read_text(encoding='utf-8')
    method,count=tokenizer(training)
    if args.tokenizer:
        from tokenizers import Tokenizer
        tok=Tokenizer.from_file(str(args.tokenizer))
        method='tokenizer.json sha256 '+hashlib.sha256(args.tokenizer.read_bytes()).hexdigest()
        def count(s):
            return len(tok.encode(s,add_special_tokens=False).ids)
    def pack(keys):
        return '\n\n'.join((ROOT/CAT[k]['path']).read_text(encoding='utf-8') for k in sorted(keys))
    rows=[]
    for task,paths,risk in CASES:
        route_result=route(task,paths,risk)
        common='\n'.join([task,*paths,(ROOT/'core/POLICY.md').read_text(encoding='utf-8')])
        full=common+'\n'+pack(CAT)
        routed=common+'\n'+pack(route_result['selected'])
        rows.append(dict(task=task,paths=paths,risk=route_result['risk'],modules=len(route_result['selected']),
                         full=count(full),routed=count(routed),full_sha256=hashlib.sha256(full.encode()).hexdigest(),
                         routed_sha256=hashlib.sha256(routed.encode()).hexdigest()))
    print(json.dumps(dict(method=method,cases=rows,full=sum(r['full'] for r in rows),
                          routed=sum(r['routed'] for r in rows)),indent=2,ensure_ascii=True))


if __name__ == '__main__':
    main()

