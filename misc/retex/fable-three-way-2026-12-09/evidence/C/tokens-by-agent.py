import json,glob,os,sys
P=os.path.expanduser("~/.claude/projects/-home-bastien-work-arch-gm-fable-team"); S="5e544e01-e698-471b-94ed-f34e5a0a191b"
def tally(f,since="",until="9999"):
    a=[0,0,0,0];peak=0;ts=[]
    for l in open(f):
        try:d=json.loads(l)
        except: continue
        t=d.get("timestamp") or ""
        if t and not(since<=t<=until): continue
        if t: ts.append(t)
        m=d.get("message");u=m.get("usage") if isinstance(m,dict) else None
        if not u or d.get("type")!="assistant": continue
        a[0]+=1;a[1]+=u.get("cache_read_input_tokens",0);a[2]+=u.get("cache_creation_input_tokens",0);a[3]+=u.get("output_tokens",0)
        peak=max(peak,u.get("input_tokens",0)+u.get("cache_read_input_tokens",0)+u.get("cache_creation_input_tokens",0))
    ts.sort()
    return a,peak,(ts[0][11:19] if ts else ""),(ts[-1][11:19] if ts else "")
for f in sorted(glob.glob(f"{P}/{S}/subagents/*.jsonl")):
    meta=json.load(open(f.replace(".jsonl",".meta.json")))
    a,p,t0,t1=tally(f)
    print(f"{meta['agentType']:14s} {meta['description'][:32]:32s} {t0}-{t1} turns {a[0]:4d} read {a[1]/1e6:6.2f}M write {a[2]/1e6:5.2f}M out {a[3]/1e3:6.1f}k peak {p/1e3:.0f}k")
for lab,s,u in [("main w1","2026-12-09T14:00","2026-12-09T15:30"),("main w2","2026-12-09T15:30","2026-12-09T16:00")]:
    a,p,t0,t1=tally(f"{P}/{S}.jsonl",s,u)
    print(lab,t0,t1,"turns",a[0],"read %.2fM write %.2fM out %.1fk peak %dk"%(a[1]/1e6,a[2]/1e6,a[3]/1e3,p/1e3))
print("---")
for lab,s,u in [("pre-code read 14:17-14:21",'2026-12-09T14:17','2026-12-09T14:21'),("chunks11-16 14:21-15:15:15","2026-12-09T14:21","2026-12-09T15:15:15"),("chunk17+report 15:15:15-15:25:30","2026-12-09T15:15:15","2026-12-09T15:25:31"),("resume 15:33-15:47","2026-12-09T15:33","2026-12-09T15:47")]:
    a,p,t0,t1=tally(f"{P}/{S}.jsonl",s,u)
    print(lab,"turns",a[0],"read %.2fM write %.2fM out %.1fk peak %dk avgctx %dk"%(a[1]/1e6,a[2]/1e6,a[3]/1e3,p/1e3,(a[1]+a[2])/max(a[0],1)/1e3))
