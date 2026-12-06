"""Reads SOURCE_CHECK.csv and marks founders as source-checked in index.html.

A founder gets ``checked:true`` only when all three review columns are ``Y``:
``I_opened_it (Y/N)``, ``college_matches (Y/N)`` and ``role_matches (Y/N)``.
Rows with any ``N`` are listed so you can fix or delete them; blank rows are
left unchecked and keep the honest "public source" badge.

The script is idempotent: re-running it will not duplicate the flag and will
report founders that were already marked.

Usage (from anywhere):
    python tools/apply_source_check.py             # apply changes
    python tools/apply_source_check.py --dry-run   # preview only

Exit code is 1 only when the CSV/HTML cannot be read or required columns are
missing. Rows that need fixing are reported but do not fail the run.
"""
import argparse
import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML_PATH = os.path.join(ROOT, "index.html")
CSV_PATH = os.path.join(ROOT, "SOURCE_CHECK.csv")

OPEN_COL = "I_opened_it (Y/N)"
COLLEGE_COL = "college_matches (Y/N)"
ROLE_COL = "role_matches (Y/N)"
REQUIRED = {"startup", "founder", "college_in_app", "source_url",
            OPEN_COL, COLLEGE_COL, ROLE_COL}


def flag(value):
    """Normalise a review cell to 'Y', 'N' or '' (accepts yes/no)."""
    v = (value or "").strip().upper()
    if v.startswith("Y"):
        return "Y"
    if v.startswith("N"):
        return "N"
    return ""


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true",
                        help="report what would change without writing index.html")
    args = parser.parse_args()

    for path in (HTML_PATH, CSV_PATH):
        if not os.path.isfile(path):
            print("ERROR: missing " + path, file=sys.stderr)
            return 1

    with open(CSV_PATH, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        headers = set(reader.fieldnames or [])
        missing = REQUIRED - headers
        if missing:
            print("ERROR: SOURCE_CHECK.csv is missing columns: "
                  + ", ".join(sorted(missing)), file=sys.stderr)
            return 1
        rows = list(reader)

    with open(HTML_PATH, encoding="utf-8", newline="") as fh:
        html = fh.read()

    marked = already = blank = 0
    problems = []

    for row in rows:
        opened = flag(row[OPEN_COL])
        college = flag(row[COLLEGE_COL])
        role = flag(row[ROLE_COL])
        name = (row["founder"] or "").strip()
        startup = (row["startup"] or "").strip()

        if "N" in (opened, college, role):
            problems.append(
                "%s (%s): college_in_app=%s | %s" % (
                    name, startup, row["college_in_app"], (row["notes"] or "").strip()))
            continue
        if not (opened == college == role == "Y"):
            blank += 1
            continue

        pattern = re.compile(
            r'\{n:"%s"[^{}]*?source:"%s"[^{}]*?\}'
            % (re.escape(name), re.escape(row["source_url"].strip())))
        match = pattern.search(html)
        if not match:
            problems.append(
                "could not find %s with source %s in index.html" % (name, row["source_url"]))
            continue

        obj = match.group(0)
        if "checked:true" in obj:
            already += 1
            continue
        if "checked:false" in obj:
            new_obj = obj.replace("checked:false", "checked:true")
        else:
            new_obj = obj[:-1] + ",checked:true}"
        html = html[:match.start()] + new_obj + html[match.end():]
        marked += 1

    if not args.dry_run and marked:
        with open(HTML_PATH, "w", encoding="utf-8", newline="") as fh:
            fh.write(html)
    elif not args.dry_run:
        html = None  # nothing to write

    prefix = "would mark" if args.dry_run else "marked"
    print("%s source-checked: %d | already checked: %d | still blank: %d"
          % (prefix, marked, already, blank))
    if problems:
        print("FIX THESE (wrong college/role, or not found):")
        for item in problems:
            print("  - " + item)
    if not args.dry_run and marked:
        print("Updated " + HTML_PATH + ". Run `npm test` to confirm nothing broke.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
