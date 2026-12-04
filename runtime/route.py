"""Deterministic advisory routing; no model calls, no network."""
import argparse,json,re,unicodedata
from pathlib import Path
# Cụm tiếng Việt (đã bỏ dấu, khớp nguyên từ) -> từ khóa rủi ro cao trong HIGH. Bổ sung cho ALIASES, vốn chỉ khớp chuỗi con có dấu.
VI_HIGH={'dang nhap':'login','dang ky':'auth','tai khoan':'auth','mat khau':'credential','xac thuc':'auth','ma hai lop':'auth','otp':'auth','phien dang nhap':'session','phan quyen':'permission','quyen truy cap':'permission','vai tro':'rbac','co so du lieu':'database','nang cap du lieu':'migration','chuyen doi du lieu':'migration','luoc do':'schema','sao luu':'database','khoi phuc':'database','xoa du lieu':'database','du lieu ca nhan':'privacy','thong tin ca nhan':'privacy','can cuoc':'privacy','cccd':'privacy','ngay sinh':'privacy','trien khai':'deploy','may chu that':'deploy','ha tang':'infra','dong bo':'sync','ngoai tuyen':'offline','bao mat':'security','lo hong':'vulnerability','ma hoa':'security','khoa bi mat':'secret','thu vien moi':'dependency','goi phu thuoc':'dependency','thanh toan':'payment','chuyen khoan':'payment','goi api':'api'}
def vi_strip(x):
 x=unicodedata.normalize('NFD',x.replace('đ','d').replace('Đ','D'))
 return ''.join(c for c in x if unicodedata.category(c)!='Mn').lower()
CAT=json.loads(Path(__file__).with_name('catalog.json').read_text(encoding='utf-8'))
HIGH={'auth','login','session','rbac','permission','api','database','migration','schema','dependency','deploy','infra','privacy','secret','credential','offline','sync','security','pentest','container','docker','mcp','webhook','release','ci','oauth','jwt','apikey','payment','vulnerability'}
ALIASES={'phân quyền':'auth','đăng nhập':'login','cơ sở dữ liệu':'database','bảo mật':'security','triển khai':'deploy','lỗ hổng':'vulnerability','kiểm thử':'test','sửa lỗi':'bug','kiến trúc':'architecture','tiết kiệm':'budget','đồng bộ':'sync','giao diện':'ui','tài liệu':'docs','mật khẩu':'credential','xác thực':'auth','thanh toán':'payment','phan quyen':'auth','dang nhap':'login','xac thuc':'auth','co so du lieu':'database','bao mat':'security','trien khai':'deploy','lo hong':'vulnerability','mat khau':'credential','thanh toan':'payment','dong bo':'sync','api key':'apikey','access token':'credential','refresh token':'credential','secret key':'secret','private key':'secret','tự đánh giá':'judge','tu danh gia':'judge','chọn model':'model','chon model':'model'}
def route(task,paths=(),risk='R1',extra=()):
 if risk not in ('R0','R1','R2'): raise ValueError('invalid risk')
 paths=[str(p).replace(chr(92),'/') for p in paths]
 s=re.sub(r'(?<=[a-z])(?=[A-Z])',' ',task+' '+' '.join(paths)).lower().replace('_',' ').replace('\\','/')
 t=vi_strip(s)
 for a,b in ALIASES.items(): s=s.replace(a,' '+b+' ')
 s+=' '+' '.join(sorted({b for a,b in VI_HIGH.items() if re.search(r'(?<!\w)'+re.escape(a)+r'(?!\w)',t)}))
 words=set(re.findall(r'[\w]+',s)); hits=words & HIGH
 if hits or any(Path(p).name.lower() in {'dockerfile','package.json','package-lock.json','pyproject.toml','requirements.txt','go.mod','cargo.toml','composer.json','pnpm-lock.yaml','yarn.lock'} for p in paths) or any(re.search(r'(^|/)(\.github|\.env|migrations|infra|auth)(/|\.|$)',p.lower().replace('\\','/')) for p in paths): risk='R2'
 elif risk=='R0' and (not paths or any(not p.lower().endswith(('.md','.txt')) for p in paths)): risk='R1'
 required={'context-budget','context-navigation','git-scope','qa-test','quality-gate'}
 if risk!='R0': required|={'qa-review','qa-self-eval','engineering-reuse','security-source','security-secrets','security-dependency','security-infra'}
 if risk=='R2': required|={'security-threat','security-data','qa-regression','security-remediation','devops-release'}
 selected={k for k,v in CAT.items() if any(x in s if ' ' in x else x in words for x in v['keywords'])}
 if set(extra)-CAT.keys(): raise ValueError('unknown module')
 stack_modules={'Dockerfile':('security-container','security-infra'), 'go.mod':('security-dependency',), 'Cargo.toml':('security-dependency',), 'pyproject.toml':('security-dependency',), 'package.json':('security-dependency',)}
 for path in paths:
  for filename,modules in stack_modules.items():
   if Path(path).name.casefold()==filename.casefold(): selected.update(modules)
 selected|=set(extra)|required
 dependencies={'skill-discovery':('skill-governance','security-dependency'), 'engineering-migration':('engineering-integrity','qa-regression'), 'devops-release':('devops-ci',), 'security-api':('architecture-contracts',)}
 stack=list(selected)
 while stack:
  missing=set(dependencies.get(stack.pop(),()))-selected
  selected.update(missing)
  stack.extend(missing)
 return {'risk':risk,'risk_signals':sorted(hits),'mandatory':sorted(required),'selected':sorted(selected),'load':[CAT[k]['path'] for k in sorted(selected)],'advisory':True,'roles':['implementer']+(['reviewer'] if risk!='R0' else [])+(['independent security reviewer'] if risk=='R2' else [])}
if __name__=='__main__':
 p=argparse.ArgumentParser(); p.add_argument('task'); p.add_argument('--path',action='append',default=[]); p.add_argument('--risk',choices=['R0','R1','R2'],default='R1'); p.add_argument('--add',action='append',default=[]); a=p.parse_args(); print(json.dumps(route(a.task,a.path,a.risk,a.add),indent=2))
