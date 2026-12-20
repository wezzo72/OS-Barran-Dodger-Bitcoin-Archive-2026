#!/usr/bin/env python3
"""Generate six human-readable PDF exports from the actual preservation registers."""
import collections
import csv
import json
import pathlib
from datetime import datetime, timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, LongTable, TableStyle, PageBreak

REG = pathlib.Path("registry")
WEB = pathlib.Path("website")
OUT = pathlib.Path("reports")
OUT.mkdir(parents=True, exist_ok=True)
STAMP = datetime.now(timezone.utc).isoformat()

def read_jsonl(path):
    rows=[]
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try: rows.append(json.loads(line))
            except Exception: continue
    return rows

def para(value, style):
    return Paragraph(str(value if value is not None else "").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;"), style)

def build_pdf(filename, title, subtitle, headers, rows, widths=None, landscape_page=True):
    page = landscape(A3) if landscape_page else A3
    doc=SimpleDocTemplate(str(OUT/filename),pagesize=page,rightMargin=12*mm,leftMargin=12*mm,topMargin=12*mm,bottomMargin=12*mm)
    styles=getSampleStyleSheet()
    small=ParagraphStyle("small",parent=styles["BodyText"],fontName="Helvetica",fontSize=5.5,leading=7,alignment=TA_LEFT,wordWrap="CJK")
    head=ParagraphStyle("head",parent=styles["BodyText"],fontName="Helvetica-Bold",fontSize=6,leading=7,textColor=colors.white)
    story=[Paragraph(title,styles["Title"]),Paragraph(subtitle,styles["Normal"]),Spacer(1,5*mm)]
    data=[[para(h,head) for h in headers]]
    for row in rows:
        data.append([para(v,small) for v in row])
    if len(data)==1:
        data.append([para("No records available in the source register.",small)]+[para("",small) for _ in headers[1:]])
    table=LongTable(data,colWidths=widths,repeatRows=1,splitByRow=1)
    table.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#333333")),
        ("GRID",(0,0),(-1,-1),0.25,colors.HexColor("#999999")),
        ("VALIGN",(0,0),(-1,-1),"TOP"),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F1F1F1")]),
        ("LEFTPADDING",(0,0),(-1,-1),3),("RIGHTPADDING",(0,0),(-1,-1),3),
        ("TOPPADDING",(0,0),(-1,-1),2),("BOTTOMPADDING",(0,0),(-1,-1),2),
    ]))
    story.append(table)
    doc.build(story)

def main():
    records=read_jsonl(REG/"MASTER_PRESERVATION_REGISTER.jsonl")
    webrows=read_jsonl(WEB/"WEBSITE_PRESERVATION_REGISTER.jsonl")
    verified=[r for r in records if r.get("timestamp_status")=="bitcoin-proof-verified"]
    pending=[r for r in records if r.get("timestamp_status")!="bitcoin-proof-verified"]
    repos=collections.defaultdict(list)
    for r in records: repos[r.get("repository","unknown")].append(r)
    inv=[]
    for name, items in sorted(repos.items()):
        inv.append((name,len(items),sum(int(x.get("size_bytes",0) or 0) for x in items),len({x.get("sha256") for x in items}),sum(1 for x in items if x.get("timestamp_status")=="bitcoin-proof-verified")))
    # A. Full file/version register.
    master=[(r.get("preservation_id",""),r.get("repository","")+" / "+r.get("path",""),r.get("size_bytes",""),r.get("sha256",""),r.get("timestamp_status",""),r.get("source_url","")) for r in records]
    build_pdf("A_MASTER_PRESERVATION_REGISTER.pdf","A. Master Preservation Register",f"Generated {STAMP} | {len(records)} file-version records | Source: registry/MASTER_PRESERVATION_REGISTER.jsonl",["Preservation ID","Repository / path","Bytes","SHA-256","Timestamp status","Source URL"],master,[35*mm,105*mm,18*mm,70*mm,45*mm,105*mm])
    # B. Repository inventory.
    build_pdf("B_REPOSITORY_INVENTORY_REPORT.pdf","B. Repository Inventory Report",f"Generated {STAMP} | {len(repos)} repositories represented in the actual content register",["Repository","File versions","Total bytes","Unique digests","Bitcoin proofs verified"],inv,[130*mm,35*mm,45*mm,45*mm,55*mm])
    # C. Website register.
    website=[(r.get("record_type",""),r.get("url",""),r.get("title",""),r.get("size_bytes",""),r.get("sha256",""),r.get("status","")) for r in webrows]
    build_pdf("C_WEBSITE_PRESERVATION_REGISTER.pdf","C. Website Preservation Register",f"Generated {STAMP} | {len(webrows)} captured page/resource records | Source: website/WEBSITE_PRESERVATION_REGISTER.jsonl",["Type","URL","Page title","Bytes","SHA-256","Status"],website,[18*mm,115*mm,65*mm,20*mm,70*mm,30*mm])
    # D. Timestamp register, including pending and verified states.
    ts=[(r.get("preservation_id",""),r.get("repository","")+" / "+r.get("path",""),r.get("sha256",""),r.get("timestamp_status",""),r.get("ots_proof_path",""),r.get("notes","")) for r in records]
    build_pdf("D_BITCOIN_TIMESTAMP_VERIFICATION_REGISTER.pdf","D. Bitcoin Timestamp Verification Register",f"Generated {STAMP} | {len(verified)} verified Bitcoin proofs; {len(pending)} pending or unverified records",["Preservation ID","File","SHA-256","Status","OTS receipt path","Verifier notes"],ts,[35*mm,100*mm,65*mm,42*mm,65*mm,60*mm])
    # E. Version history: every unique repo/path/digest tuple is retained.
    hist=sorted(records,key=lambda r:(r.get("repository",""),r.get("path",""),r.get("first_seen_utc",""),r.get("sha256","")))
    history=[(r.get("first_seen_utc",""),r.get("last_seen_utc",""),r.get("repository",""),r.get("path",""),r.get("sha256",""),"present" if r.get("present_in_latest_successful_scan") else "not seen in latest successful scan") for r in hist]
    build_pdf("E_HISTORICAL_PRESERVATION_CHANGE_REGISTER.pdf","E. Historical Preservation and Version Register",f"Generated {STAMP} | Each row is a retained (repository, path, SHA-256) version",["First seen UTC","Last seen UTC","Repository","Path","SHA-256","Latest scan status"],history,[40*mm,40*mm,65*mm,90*mm,65*mm,45*mm])
    # F. Executive register generated from actual records.
    summary=[
        ("Repositories represented in content register",len(repos)),
        ("File-version records",len(records)),
        ("Unique SHA-256 content digests",len({r.get("sha256") for r in records if r.get("sha256")})),
        ("Total bytes represented",sum(int(r.get("size_bytes",0) or 0) for r in records)),
        ("Bitcoin timestamp proofs verified",len(verified)),
        ("Timestamp records pending or unverified",len(pending)),
        ("Website page/resource captures",len(webrows)),
    ]
    build_pdf("F_EXECUTIVE_PRESERVATION_REPORT.pdf","F. Executive Preservation Report",f"Generated {STAMP}. Counts are derived only from the registers present at generation time; missing registers are not treated as zero-coverage proof.",["Metric","Actual register-derived value"],summary,[150*mm,100*mm])
    print("Generated 6 PDFs in reports/ from available JSONL registers.")
    print(f"File versions: {len(records)}; website records: {len(webrows)}; verified Bitcoin proofs: {len(verified)}; pending/unverified: {len(pending)}")
if __name__=="__main__":
    main()
