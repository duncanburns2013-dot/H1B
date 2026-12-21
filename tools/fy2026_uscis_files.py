"""Turn the USCIS H-1B Employer Data Hub FY2026 crosstab pull into the two files build.py reads.

Measure: New Employment Approval + Change of Employer Approval (workers newly placed at the
employer; renewals, amendments and same-employer changes excluded). The MA file filters
Petitioner State = MA; the national file keeps the top 100 petitioners on that measure.

Usage: python tools/fy2026_uscis_files.py uscis_h1b_datahub_fy2026_approvals.json data/"""
import json, sys, os
from openpyxl import Workbook

src, outdir = sys.argv[1], sys.argv[2]
d = json.load(open(src, encoding="utf-8"))
M = ("New Employment Approval", "Change of Employer Approval")
val = lambda o: sum(o.get(m, 0) for m in M)

def write(path, rows, title):
    wb = Workbook(); ws = wb.active
    ws.append([title]); ws.append(["Employer (Petitioner) Name", "New Employment + Change of Employer Approvals"])
    for n, v in rows: ws.append([n, v])
    wb.save(path)

ma = sorted(((n, val(o)) for n, o in d["ma"].items() if n != "Null" and val(o) > 0), key=lambda t: -t[1])
nat = sorted(((n, val(o)) for n, o in d["national"].items() if n != "Null"), key=lambda t: -t[1])[:100]
note = "%s; retrieved %s" % (d["source"], d["retrieved"])
write(os.path.join(outdir, "Approvals_Receipts_MA.xlsx"), ma, note + "; Petitioner State = MA")
write(os.path.join(outdir, "Approvals_Receipts_National.xlsx"), nat, note + "; top 100 nationally")
print("MA employers:", len(ma), "top:", ma[:3])
print("National top 100 total:", sum(v for _, v in nat), "top:", nat[:3])
