"""Recompute every figure the FY2026 deep-dive, Amazon and law-firm text quotes.
Same row rules as build.py: worksite state 'MA', VISA_CLASS starting 'H-1B', all four quarters.
Run from the repo root (needs python-calamine; output is tools/fy2026_text_figures.json, retrieved 2026-12-21):
    python tools/fy2026_text_figures.py data/LCA_Disclosure_Data_FY2026_Q1.xlsx ... _Q4.xlsx > tools/fy2026_text_figures.json
"Bodyshop" share = build.OUTSOURCING_MA minus the consulting names excluded below."""
import sys, re, json, statistics as st
from collections import Counter, defaultdict
from python_calamine import CalamineWorkbook
sys.path.insert(0, ".")
import build  # WAGE_MULT, OUTSOURCING_MA, CONSULTING, SHORT_SOC

COLS = ["CASE_NUMBER", "CASE_STATUS", "DECISION_DATE", "VISA_CLASS", "JOB_TITLE", "SOC_TITLE",
        "EMPLOYER_NAME", "WORKSITE_CITY", "WORKSITE_STATE", "NAICS_CODE", "PW_WAGE_LEVEL",
        "WAGE_RATE_OF_PAY_FROM", "WAGE_UNIT_OF_PAY", "PREVAILING_WAGE", "PW_UNIT_OF_PAY",
        "AGENT_REPRESENTING_EMPLOYER", "LAWFIRM_NAME_BUSINESS_NAME", "H_1B_DEPENDENT"]

def ann(v, unit):
    try: return float(v) * build.WAGE_MULT.get(str(unit).strip().lower(), 1)
    except (TypeError, ValueError): return None

ma, nat_lvl, qcount, seen = [], Counter(), Counter(), set()
for path in sys.argv[1:]:
    q = re.search(r"Q([1-4])", path).group(1)
    rows = CalamineWorkbook.from_path(path).get_sheet_by_index(0).iter_rows()
    h = [str(x).strip() for x in next(rows)]
    missing = [c for c in COLS if c not in h]
    if missing: sys.exit("%s missing %s" % (path, missing))
    ix = {c: h.index(c) for c in COLS}
    for r in rows:
        if not str(r[ix["VISA_CLASS"]]).startswith("H-1B"): continue
        lvl = str(r[ix["PW_WAGE_LEVEL"]] or "").strip()
        if lvl: nat_lvl[lvl] += 1
        if r[ix["WORKSITE_STATE"]] != "MA": continue
        d = {c: r[i] for c, i in ix.items()}
        if d["CASE_NUMBER"] in seen: continue
        seen.add(d["CASE_NUMBER"]); qcount["Q" + q] += 1
        d["ANN"] = ann(d["WAGE_RATE_OF_PAY_FROM"], d["WAGE_UNIT_OF_PAY"])
        d["PWA"] = ann(d["PREVAILING_WAGE"], d["PW_UNIT_OF_PAY"])
        d["LVL"] = lvl
        for k in ("EMPLOYER_NAME", "WORKSITE_CITY", "JOB_TITLE", "SOC_TITLE", "LAWFIRM_NAME_BUSINESS_NAME"):
            d[k] = str(d[k] or "").strip()
        ma.append(d)

N = len(ma)
pct = lambda a, b: round(100.0 * a / b, 1) if b else 0
med = lambda xs: round(st.median([x for x in xs if x])) if any(xs) else 0
out = {"total": N, "by_quarter": dict(sorted(qcount.items())),
       "employers_raw_nunique": len({d["EMPLOYER_NAME"] for d in ma}),
       "status_pct": {k: pct(v, N) for k, v in Counter(d["CASE_STATUS"] for d in ma).items()},
       "median_wage": med([d["ANN"] for d in ma])}

# wage levels, MA vs national
L = Counter(d["LVL"] for d in ma); lt = sum(L[x] for x in ("I", "II", "III", "IV"))
nt = sum(nat_lvl[x] for x in ("I", "II", "III", "IV"))
out["levels_pct"] = {x: pct(L[x], lt) for x in ("I", "II", "III", "IV")}
out["levels_pct_national"] = {x: pct(nat_lvl[x], nt) for x in ("I", "II", "III", "IV")}
out["level_median_offered"] = {x: med([d["ANN"] for d in ma if d["LVL"] == x]) for x in ("I", "II", "III", "IV")}
out["level_median_gap_offered_minus_pw"] = {
    x: med([d["ANN"] - d["PWA"] for d in ma if d["LVL"] == x and d["ANN"] and d["PWA"]]) for x in ("I", "II", "III", "IV")}

# occupations
soc = Counter(d["SOC_TITLE"] for d in ma)
out["soc_top"] = [(build.SHORT_SOC.get(k, k), v, pct(v, N)) for k, v in soc.most_common(15)]
medsci = [k for k in soc if re.search(r"Medical Scientists|Biochemists|Molecular and Cellular", k)]
out["medsci_roles_pct"] = pct(sum(soc[k] for k in medsci), N)

# cities
city = defaultdict(list)
for d in ma: city[d["WORKSITE_CITY"].upper()].append(d["ANN"])
top = sorted(city, key=lambda c: -len(city[c]))[:15]
out["cities"] = [(c.title(), len(city[c]), med(city[c])) for c in top]

# sectors
n2 = Counter(str(d["NAICS_CODE"])[:2] for d in ma)
out["naics54_pct"] = pct(n2["54"], N); out["health_plus_edu_pct"] = pct(n2["62"] + n2["61"], N)

# software developers
sw = [d for d in ma if d["SOC_TITLE"] == "Software Developers"]
swl = Counter(d["LVL"] for d in sw); swt = sum(swl[x] for x in ("I", "II", "III", "IV"))
out["sw"] = {"count": len(sw), "level_total": swt, "I_pct": pct(swl["I"], swt),
             "III_IV_pct": pct(swl["III"] + swl["IV"], swt), "II_plus_pct": pct(swt - swl["I"], swt)}

# biotech (build.py definition)
bio = [d for d in ma if str(d["NAICS_CODE"]).startswith(("3254", "5417"))]
bc = Counter(d["WORKSITE_CITY"].upper() for d in bio)
out["bio"] = {"total": len(bio), "pct": pct(len(bio), N), "top5": bc.most_common(5),
              "cam_bos_pct": pct(bc["CAMBRIDGE"] + bc["BOSTON"], len(bio))}

# academia (build.py definition)
acad = [d for d in ma if re.search("UNIVERSITY|COLLEGE|INSTITUTE OF TECHNOLOGY", d["EMPLOYER_NAME"].upper())]
ac = Counter(d["EMPLOYER_NAME"].upper() for d in acad)
al = Counter(d["LVL"] for d in acad); alt = sum(al[x] for x in ("I", "II", "III", "IV"))
out["acad"] = {"top10": ac.most_common(10), "top10_sum": sum(v for _, v in ac.most_common(10)),
               "I_II_pct": pct(al["I"] + al["II"], alt), "all_I_II_pct": pct(L["I"] + L["II"], lt)}

# Level I concentration
l1 = [d for d in ma if d["LVL"] == "I"]
hu = [d for d in l1 if re.search(r"HOSPITAL|UNIVERSITY|COLLEGE|MEDICAL|HEALTH|BRIGHAM|DANA-FARBER|CHILDREN|INSTITUTE OF TECHNOLOGY", d["EMPLOYER_NAME"].upper())]
out["level1_hosp_univ_pct"] = pct(len(hu), len(l1))

# Amazon Boston (method from commit 4b2bf0d: four entities, Boston worksite, certified, titles merged by case)
AMZ = re.compile(r"^AMAZON(\.COM SERVICES| WEB SERVICES| DEVELOPMENT CENTER| DATA SERVICES)")
amz = [d for d in ma if AMZ.search(d["EMPLOYER_NAME"].upper()) and d["WORKSITE_CITY"].upper() == "BOSTON"
       and d["CASE_STATUS"] == "Certified"]
roles = defaultdict(list); disp = {}
for d in amz:
    k = re.sub(r"\s+", " ", d["JOB_TITLE"].upper()); roles[k].append(d["ANN"]); disp.setdefault(k, d["JOB_TITLE"].title())
ra = {k: (len(v), round(st.mean([x for x in v if x]))) for k, v in roles.items() if any(v)}
best = max(ra, key=lambda k: ra[k][1])
sde = sum(c for k, (c, a) in ra.items() if "SOFTWARE DEV" in k or k.startswith("SDE"))
bands = [0, 100000, 130000, 160000, 200000, float("inf")]
out["amazon"] = {"certified": len(amz), "roles": len(ra), "median_role_avg": round(st.median([a for c, a in ra.values()])),
                 "top_role": (disp[best], ra[best][1]), "sde": sde, "sde_pct": pct(sde, len(amz)),
                 "band_counts": [sum(c for c, a in ra.values() if lo <= a < hi) for lo, hi in zip(bands, bands[1:])],
                 "js": [{"t": disp[k], "c": c, "a": a} for k, (c, a) in sorted(ra.items(), key=lambda x: (-x[1][0], -x[1][1]))]}
out["amazon"]["ge130_pct"] = pct(sum(out["amazon"]["band_counts"][2:]), len(amz))

# law firms
FIRM = [("BERRY APPLEMAN", "Berry Appleman & Leiden"), ("FRAGOMEN", "Fragomen Del Rey"),
        ("WOLFSDORF|WR IMMIGRATION", "Wolfsdorf / WR Immigration"), ("OGLETREE", "Ogletree Deakins"),
        ("CORPORATE IMMIGRATION PARTNERS", "Corporate Immigration Partners"), ("IANDOLI", "Iandoli Desai & Cronin"),
        ("ERICKSON IMMIGRATION", "Erickson Immigration Group"), (r"^EY LAW|ERNST & YOUNG LAW|ERNST AND YOUNG LAW", "EY Law"),
        ("CLARK LAU", "Clark Lau"), ("JACKSON LEWIS", "Jackson Lewis"), ("^MINTZ|MINTZ, LEVIN", "Mintz"),
        ("DUANE MORRIS", "Duane Morris"), ("ZULKIE", "Zulkie Partners"), ("HUNTON", "Hunton Andrews Kurth"),
        ("GREEN AND SPIEGEL|GREEN & SPIEGEL", "Green and Spiegel")]
def firm(n):
    u = n.upper()
    for pat, name in FIRM:
        if re.search(pat, u): return name
    return re.sub(r"[^A-Z0-9 ]", "", u).replace(" LLP", "").replace(" PLLC", "").replace(" PC", "").replace(" LLC", "").strip()
agent = [d for d in ma if str(d["AGENT_REPRESENTING_EMPLOYER"]).strip().upper() in ("Y", "YES")]
fc = Counter(firm(d["LAWFIRM_NAME_BUSINESS_NAME"]) for d in agent if d["LAWFIRM_NAME_BUSINESS_NAME"])
STAFF = [k for k in build.OUTSOURCING_MA if k not in ("CONSULTING GROUP", "BAIN AND COMPANY", "BAIN & COMPANY",
         "MCKINSEY", "ERNST AND YOUNG", "KPMG", "PRICEWATERHOUSE", "DELOITTE", "ACCENTURE", "SAPIENT")]
isb = lambda d: any(k in d["EMPLOYER_NAME"].upper() for k in STAFF)
fb = defaultdict(lambda: [0, 0]); fe = defaultdict(Counter)
for d in agent:
    f = firm(d["LAWFIRM_NAME_BUSINESS_NAME"]); fb[f][0] += 1; fb[f][1] += isb(d); fe[f][d["EMPLOYER_NAME"]] += 1
top15 = fc.most_common(15)
out["firms"] = {"agent_pct": pct(len(agent), N), "distinct": len(fc), "top10_share_pct": pct(sum(v for _, v in fc.most_common(10)), len(agent)),
                "top15": top15, "bodyshop_list": STAFF, "bodyshop_pct": pct(sum(isb(d) for d in ma), N),
                "max_bodyshop_share_top15": max((pct(fb[f][1], fb[f][0]), f) for f, _ in top15),
                "h1b_dependent_pct": pct(sum(str(d["H_1B_DEPENDENT"]).upper() in ("Y", "YES") for d in ma), N),
                "top_clients": {f: fe[f].most_common(3) for f, _ in top15[:6]}}
HU = r"HOSPITAL|UNIVERSITY|COLLEGE|MEDICAL|HEALTH|BRIGHAM|DANA-FARBER|CHILDREN|INSTITUTE OF TECHNOLOGY"
wor = [d for d in ma if d["WORKSITE_CITY"].upper() == "WORCESTER"]
out["checks"] = {
    "worcester_hosp_univ_pct": pct(sum(bool(re.search(HU, d["EMPLOYER_NAME"].upper())) for d in wor), len(wor)),
    "worcester_top_employers": Counter(d["EMPLOYER_NAME"] for d in wor).most_common(5),
    "all_hosp_univ_pct": pct(sum(bool(re.search(HU, d["EMPLOYER_NAME"].upper())) for d in ma), N),
    "amazon_under_100k": [(disp[k], c, a) for k, (c, a) in ra.items() if a < 100000],
    "self_filed_pct": round(100 - out["firms"]["agent_pct"], 1)}
roman = lambda s: re.sub(r"\b(Ii|Iii|Iv|Vi|Ml|Ai|Sde|Ux|Qa|It|Hr|Aws|Bi)\b", lambda m: m.group(0).upper(), s)
for r in out["amazon"]["js"]: r["t"] = roman(r["t"])
json.dump(out, sys.stdout, indent=1, default=str)
