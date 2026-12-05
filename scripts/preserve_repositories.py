#!/usr/bin/env python3
import csv, hashlib, json, os, pathlib, subprocess, sys, urllib.parse, urllib.request
from datetime import datetime, timezone

OWNER=os.environ.get("GITHUB_OWNER","wezzo72")
TOKEN=os.environ.get("GH_TOKEN","")
REPO=os.environ.get("GITHUB_REPOSITORY","")
API="https://api.github.com"
H={"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"WitnessRemainsPreservation/1.0"}
if TOKEN: H["Authorization"]="Bearer "+TOKEN
REG=pathlib.Path("registry"); PROOFS=pathlib.Path("proofs")
REG.mkdir(exist_ok=True); PROOFS.mkdir(exist_ok=True)
def now(): return datetime.now(timezone.utc).isoformat()
def getj(url):
    req=urllib.request.Request(url,headers=H)
    with urllib.request.urlopen(req,timeout=90) as r: return json.loads(r.read().decode())
def safe(s): return "".join(c if c.isalnum() or c in "._-" else "_" for c in s)[:150]
def main():
    source_names = ["Backup","pdf-archive","Barrandodger","New","barran-dodger-archive","barrandodger-rebuild","barran-dodger-ministry","Myaidrive","-church-of-barran-dodger","bd-press-editions","barrandodger-creative-discovery","golden-witness-publishing-house","golden-witness-preservation","urgent-barran-dodger-appeal","THE-WITNESS-REMAINS-COMPLETE-WORKS-LIBRARY","witness-remains-books","barran-dodger-full-mirror","wezzo72.github.io","witness-remains-kronos","the-witness-remains-blockchain-registry"]
    repos=[]
    errors=[]
    for name in source_names:
        try:
            meta=getj(f"{API}/repos/{OWNER}/{urllib.parse.quote(name,safe='')}")
            repos.append(meta)
        except Exception as e:
            errors.append(f"{OWNER}/{name}: repository metadata unavailable: {type(e).__name__}: {e}")
    central=REPO.split("/")[-1].lower()
    repos=[x for x in repos if x["name"].lower()!=central]
    rows=[]
    for repo in repos:
        full=repo["full_name"]; branch=repo.get("default_branch") or "main"
        try:
            tree=getj(f"{API}/repos/{full}/git/trees/{urllib.parse.quote(branch,safe='')}?recursive=1")
            if tree.get("truncated"): errors.append(f"{full}: recursive tree truncated; scan incomplete.")
            for obj in tree.get("tree",[]):
                if obj.get("type")!="blob": continue
                path=obj["path"]
                raw=f"https://raw.githubusercontent.com/{full}/{urllib.parse.quote(branch,safe='')}/{urllib.parse.quote(path,safe='/')}"
                try:
                    req=urllib.request.Request(raw,headers={"User-Agent":"WitnessRemainsPreservation/1.0"})
                    with urllib.request.urlopen(req,timeout=180) as resp: data=resp.read()
                    digest=hashlib.sha256(data).hexdigest()
                    pid="WR-"+hashlib.sha256(f"{full}\n{path}\n{digest}".encode()).hexdigest()[:32].upper()
                    path_key=hashlib.sha256(path.encode("utf-8")).hexdigest()[:16]
                    proof=PROOFS/safe(full)/(path_key+".ots")
                    proof.parent.mkdir(parents=True,exist_ok=True)
                    status="hash-calculated"; note=""
                    if not proof.exists():
                        tmp=pathlib.Path("/tmp")/(hashlib.sha256((full+path).encode()).hexdigest()+".source")
                        tmp.write_bytes(data)
                        p=subprocess.run(["ots","stamp",str(tmp)],capture_output=True,text=True)
                        generated=pathlib.Path(str(tmp)+".ots")
                        if p.returncode==0 and generated.exists():
                            proof.write_bytes(generated.read_bytes()); status="timestamp-submitted-pending"
                        else: note=(p.stdout+p.stderr)[-1000:]
                        tmp.unlink(missing_ok=True); generated.unlink(missing_ok=True)
                    else: status="proof-file-present-needs-verification"
                    rows.append({"preservation_id":pid,"repository":full,"repository_url":repo["html_url"],"branch":branch,"path":path,"source_url":f"https://github.com/{full}/blob/{branch}/{urllib.parse.quote(path,safe='/')}","git_blob_sha":obj.get("sha",""),"size_bytes":len(data),"sha256":digest,"observed_utc":now(),"timestamp_status":status,"ots_proof_path":str(proof) if proof.exists() else "","bitcoin_transaction_id":"","notes":note})
                except Exception as e: errors.append(f"{full}:{path}: {type(e).__name__}: {e}")
        except Exception as e: errors.append(f"{full}: {type(e).__name__}: {e}")
    fields=["preservation_id","repository","repository_url","branch","path","source_url","git_blob_sha","size_bytes","sha256","observed_utc","timestamp_status","ots_proof_path","bitcoin_transaction_id","notes"]
    with (REG/"MASTER_PRESERVATION_REGISTER.jsonl").open("a",encoding="utf-8") as f:
        for row in rows: f.write(json.dumps(row,ensure_ascii=False)+"\n")
    with (REG/"MASTER_PRESERVATION_REGISTER.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    report=["# Preservation run report","",f"- UTC: {now()}",f"- Repositories scanned: {len(repos)}",f"- Files fingerprinted: {len(rows)}",f"- Errors/incomplete items: {len(errors)}","",
    "Hash calculation is not Bitcoin confirmation. OpenTimestamps receipts remain pending until upgraded and independently verified. No Bitcoin transaction IDs are claimed by this run.","","## Errors / omissions"]+[f"- {x}" for x in errors]
    (REG/"RUN_REPORT.md").write_text("\n".join(report)+"\n",encoding="utf-8")
    print("\n".join(report))
if __name__=="__main__":
    try: main()
    except Exception as e: print(f"FATAL: {type(e).__name__}: {e}",file=sys.stderr); sys.exit(1)
