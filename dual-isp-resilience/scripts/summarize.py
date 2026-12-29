"""Recalculate descriptive statistics from the reported trial measurements."""
import csv
from pathlib import Path
from statistics import mean, median, stdev

source = Path(__file__).resolve().parents[1] / "data" / "trials.csv"
with source.open(newline="") as stream:
    rows = list(csv.DictReader(stream))
baseline = float(next(r["http_s"] for r in rows if r["trial"] == "D"))
optimized = [r for r in rows if r["trial"].startswith("E3-")]
for key in ("gateway_s", "server_s", "http_s"):
    values = [float(r[key]) for r in optimized]
    print(f"{key}: mean {mean(values):.3f}, median {median(values):.3f}, "
          f"range {min(values):.3f}–{max(values):.3f}, sample SD {stdev(values):.4f}")
http = [float(r["http_s"]) for r in optimized]
print(f"HTTP reduction vs D: {1-mean(http)/baseline:.2%}")
print(f"Under 5 seconds: {sum(x < 5 for x in http)}/{len(http)}")
