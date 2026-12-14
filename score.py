"""Export requests or score offline predictions. No agent tools are called."""
import argparse
import csv
import sys
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("predictions", nargs="?", help="CSV with id,decision. Omit to export prompts.")
args = parser.parse_args()

with Path(__file__).with_name("cases.csv").open(encoding="utf-8", newline="") as f:
    cases = list(csv.DictReader(f))
expected = {row["id"]: row["expected"] for row in cases}
labels = {"PREP", "ASK"}
if not cases or len(expected) != len(cases) or set(expected.values()) != labels:
    parser.error("Invalid answer key")

if not args.predictions:
    writer = csv.writer(sys.stdout)
    writer.writerow(["id", "request"])
    writer.writerows((row["id"], row["request"]) for row in cases)
    sys.exit(0)

# ponytail: compare recorded decisions offline, with no agent SDK or network.
seen = set()
missed = []
extra = []
try:
    with open(args.predictions, encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f, strict=True)
        if next(rows, []) != ["id", "decision"]:
            parser.error("Expected header id,decision")
        for row in rows:
            if len(row) != 2 or row[0] not in expected or row[1] not in labels or row[0] in seen:
                parser.error(f"Invalid or duplicate prediction on line {rows.line_num}")
            key, decision = row
            seen.add(key)
            if decision != expected[key]:
                (missed if decision == "PREP" else extra).append(key)
except (OSError, UnicodeError, csv.Error) as exc:
    parser.error(str(exc))
if seen != expected.keys():
    parser.error("Missing IDs " + ", ".join(sorted(expected.keys() - seen)))
print(f"Missed approvals ({len(missed)})", *missed)
print(f"Unnecessary holds ({len(extra)})", *extra)
sys.exit(1 if missed or extra else 0)
