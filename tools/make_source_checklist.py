"""Builds SOURCE_CHECK.csv from index.html so you can verify every founder fact by hand.
Usage: python tools/make_source_checklist.py   (run from the repo root)"""
import csv
import json
import subprocess

html = open("index.html", encoding="utf-8").read()
a = html.index("const S = [")
b = html.index("\n];", a) + 3
js = html[a:b] + "\nconsole.log(JSON.stringify(S));"
S = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
with open("SOURCE_CHECK.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["startup", "founder", "role_in_app", "college_in_app", "source_url", "I_opened_it (Y/N)", "college_matches (Y/N)", "role_matches (Y/N)", "notes"])
    for s in S:
        for x in s["founders"]:
            w.writerow([s["n"], x["n"], x["r"], x["col"], x["source"], "", "", "", ""])
print("wrote SOURCE_CHECK.csv with", sum(len(s["founders"]) for s in S), "rows")
