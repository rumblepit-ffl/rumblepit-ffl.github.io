#!/usr/bin/env python3
"""Pull the "Trade Log" tab out of an .xlsx export of the Rumble Pit - Rosters
sheet and write it as CSV for sync.py.

  python3 sync/export_trade_log.py /path/to/rosters.xlsx sync/trade_log.csv
"""
import csv, sys
import openpyxl

src, out = sys.argv[1], sys.argv[2]
wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
if "Trade Log" not in wb.sheetnames:
    raise SystemExit(f"No 'Trade Log' tab. Tabs: {wb.sheetnames}")
rows = list(wb["Trade Log"].iter_rows(values_only=True))
hdr = [h for h in rows[0] if h]
need = {"Timestamp", "Status", "Team A", "A sends", "A draft $", "Team B", "B sends", "B draft $"}
if need - set(hdr):
    raise SystemExit(f"Trade Log columns changed; missing {sorted(need - set(hdr))}. Got {hdr}")
n = 0
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(hdr)
    for r in rows[1:]:
        if not any(r):
            continue
        r = list(r)[:len(hdr)]
        if hasattr(r[0], "strftime"):
            r[0] = r[0].strftime("%m/%d/%Y %H:%M:%S")
        w.writerow(["" if v is None else v for v in r])
        n += 1
print(f"wrote {n} Trade Log rows to {out}")
