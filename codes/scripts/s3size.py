import urllib.request, urllib.parse, re, json, sys
S3="https://swe-bench-submissions.s3.amazonaws.com"
def keys(prefix):
    out=[];tok=None
    while True:
        q={"list-type":"2","prefix":prefix}
        if tok: q["continuation-token"]=tok
        b=urllib.request.urlopen(S3+"/?"+urllib.parse.urlencode(q),timeout=60).read().decode()
        out+=[(k,int(s)) for k,s in re.findall(r"<Key>([^<]*)</Key>.*?<Size>(\d+)</Size>",b,re.S)]
        m=re.search(r"<NextContinuationToken>([^<]*)</NextContinuationToken>",b)
        if "<IsTruncated>true" in b and m: tok=m.group(1)
        else: return out
agents={"20250807_openhands_gpt5":"verified","20250623_warp":"verified","20250519_trae":"verified","20250611_moatless_claude-4-sonnet-20250514":"verified","20251124_mini-v1.16.0_claude-opus-4-5-20251101":"bash-only"}
for a,sp in agents.items():
    L=keys(f"{sp}/{a}/logs/"); T=keys(f"{sp}/{a}/trajs/")
    want=[(k,s) for k,s in L if k.endswith(("/patch.diff","/report.json"))]
    inst=len({k.split("/")[-2] for k,s in L})
    allog=sum(s for k,s in L)
    print(json.dumps({"agent":a,"prefix":sp,"instances":inst,"patch+report_MB":round(sum(s for k,s in want)/1e6,1),"all_logs_MB":round(allog/1e6,1),"trajs_files":len(T),"trajs_MB":round(sum(s for k,s in T)/1e6,1),"traj_ext":sorted({k.rsplit('.',1)[-1] for k,s in T})[:4]}))
