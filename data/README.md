# data/ folder

Put the source files here, named exactly:

- `LCA_Disclosure_Data_FY2026_Q1.xlsx`, `_Q2`, `_Q3`, `_Q4` (DOL FLAG quarterly LCA files — keep original names)
- `Approvals_Receipts_MA.xlsx`          (USCIS Data Hub — Massachusetts)
- `Approvals_Receipts_National.xlsx`    (USCIS Data Hub — all states)

Each DOL LCA file holds only its own quarter, so keep **every** quarter of the
current fiscal year here; `build.py` combines Q1 through the newest and stops
if one is missing. Replace the two USCIS files each quarter.

The LCA files are 60–125 MB, too big for GitHub (100 MB limit, 25 MB in the
browser), so run `python build.py` locally for those. See `AUTOMATION.md`.
