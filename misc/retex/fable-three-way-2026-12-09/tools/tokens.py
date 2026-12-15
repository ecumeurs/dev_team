#!/usr/bin/env python3
"""Token tally for one run: tokens.py <project-dir-under-~/.claude/projects> <main-session-id> [since-ISO-UTC] [until-ISO-UTC].
Counts the main session, its subagents, and sessions in worktree project dirs sharing the prefix,
keeping only records stamped within [since, until] (use the run's start and checkpoint times)."""
import json,sys,glob,os
P=os.path.expanduser(sys.argv[1]); main=sys.argv[2]
since=sys.argv[3] if len(sys.argv)>3 else ""; until=sys.argv[4] if len(sys.argv)>4 else "9999"
# worktree dirs share the prefix; never count another run's clone (arch-gm-fable-*) under A's prefix
others=[d for d in glob.glob(P.rstrip("/")+"-*/") if "fable" not in d[len(P.rstrip("/")):]]
files=[f"{P}/{main}.jsonl"]+glob.glob(f"{P}/{main}/subagents/*.jsonl")+[f for d in others for f in glob.glob(d+"*.jsonl")]
tot={"main":[0,0,0,0,0],"sub":[0,0,0,0,0]}; peak=0; ts=[]; seen=set()
for f in files:
    k="main" if f.endswith(main+".jsonl") else "sub"
    for l in open(f):
        try: d=json.loads(l)
        except Exception: continue
        t=d.get("timestamp") or ""
        if t and not (since<=t<=until): continue
        if t: ts.append(t)
        m=d.get("message"); u=m.get("usage") if isinstance(m,dict) else None
        if not u or d.get("type")!="assistant": continue
        # one API response is logged as one record per content block, each carrying the same usage: count it once
        mid=(m.get("id") or d.get("requestId") or d.get("uuid"))
        if mid in seen: continue
        seen.add(mid)
        a=tot[k]; a[0]+=u.get("input_tokens",0); a[1]+=u.get("cache_read_input_tokens",0); a[2]+=u.get("cache_creation_input_tokens",0); a[3]+=u.get("output_tokens",0); a[4]+=1
        if k=="main": peak=max(peak,u.get("input_tokens",0)+u.get("cache_read_input_tokens",0)+u.get("cache_creation_input_tokens",0))
ts.sort(); print("files",len(files)); print("span",ts[0],ts[-1])
for k,a in tot.items(): print(k,"turns",a[4],"input",a[0],"cache_read",a[1],"cache_write",a[2],"output",a[3])
print("main context peak",peak)
