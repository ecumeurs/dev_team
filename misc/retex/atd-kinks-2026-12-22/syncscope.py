# For wave syncs / post-task syncs that ran atd check without a range: atoms atd check reported vs atoms linked from the code the wave changed
import json,re,os,subprocess,collections
from datetime import datetime as D, timedelta
def g(p,*a): return subprocess.run(['git','-C',p,*a],capture_output=True,text=True,errors='replace').stdout
runs={r['file']:r for r in json.load(open('docruns.json'))}; H=json.load(open('handbacks.json'))
hk=collections.defaultdict(str)
for h in H: hk[h['file']]+=h['msg']
inv=json.load(open('inv.json')); res=[]
fp={}
for f,r in runs.items():
    if not re.search(r'Report\**:?\**\s*\(wave-sync',hk[f]): continue
    ck=[x for x in inv if x['file']==f and 'check' in x['subs']]
    cmd=' ;; '.join(x['cmd'] for x in ck)
    if not ck or re.search(r'atd check[^\n;&|]*(\.\.|HEAD|main|--cached|[0-9a-f]{7,}|--full)',cmd): continue
    proj=next((p for p in('arch_gm','infinite_flow','startup_2','retro-hamsters-ds') if p in r['cwd']),None)
    if not proj: continue
    repo=os.path.expanduser('~/work/'+proj)
    c=None
    for h in re.findall(r'\b[0-9a-f]{7,10}\b',hk[f]):
        s=g(repo,'log','-1','--format=%H %s',h).strip()
        if s and re.search(r'(?i)sync',s): c=s.split()[0]; break
    if not c: res.append((proj,'no commit found')); continue
    if repo not in fp: fp[repo]=g(repo,'rev-list','--first-parent','--reverse','main').split()
    # first main first-parent commit containing c
    M=None
    anc=g(repo,'rev-list','--ancestry-path','--first-parent',f'{c}..main').split()
    fs=set(fp[repo]); cand=[m for m in g(repo,'rev-list','--ancestry-path','--reverse',f'{c}..main').split() if m in fs]
    if not cand: res.append((proj,'not merged')); continue
    M=cand[0]; base=g(repo,'merge-base',M+'^1',c).strip()
    files=[x for x in g(repo,'diff','--name-only',base,c).split('\n') if x and not re.match(r'(docs|specs|ui_ux|issues)/',x) and not x.endswith('.md')]
    linked=set()
    for i in range(0,len(files),80):
        linked|=set(re.findall(r'@spec-link \[\[(\w+)\]\]',g(repo,'grep','-h','@spec-link',c,'--',*files[i:i+80])))
    seen=set()
    for x in ck: seen|=set(re.findall(r'(?m)^(\w+) +\d+ +\d+ +\S+ +\w+',x.get('out','')))
    res.append((proj,c[:8],'code files',len(files),'atoms linked from them',len(linked),'atoms atd check printed',len(seen),'of the linked',len(seen&linked), 'tail-cut' if re.search(r'atd check[^\n;&]*\| *(tail|head|grep)',cmd) else ''))
for x in res: print(x)
