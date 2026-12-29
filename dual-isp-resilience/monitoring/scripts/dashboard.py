"""Read-only terminal dashboard. Run with --once for a snapshot."""
import json
import os
import re
import shutil
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "reports/snmp"
COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ
COLORS = {"OK": 92, "WARNING": 93, "CRITICAL": 91, "UNKNOWN": 95}
SYMBOL = {"OK": ".", "WARNING": "W", "CRITICAL": "!", "UNKNOWN": "?"}

def paint(s, state):
    return f"\033[{COLORS.get(state, 96)}m{s}\033[0m" if COLOR else s

def records(folder, now):
    for day in (now - timedelta(days=1), now):
        path = DATA / folder / (day.strftime("%Y-%m-%d") + ".jsonl")
        if path.exists():
            with path.open() as stream:
                for line in stream:
                    try:
                        yield json.loads(line)
                    except json.JSONDecodeError:
                        continue  # A writer may still be appending this line.

def draw():
    width = min(146, shutil.get_terminal_size().columns - 1)
    if width < 68:
        print("Widen the console to 69 columns or more.")
        return
    now = datetime.now(timezone.utc)
    report = json.loads((DATA / "latest.json").read_text())
    end = datetime.fromisoformat(report["end"])
    age = int((now - end).total_seconds())
    stale = age > 150 or age < -5
    flag = ("CLOCK SKEW" if age < -5 else "STALE") if stale else "CURRENT"
    nodes = report["devices"]
    counts = report["counts"]
    print(paint("NETWORK OPERATIONS   /   SNMPv3", "title"),
          now.strftime("   %Y-%m-%d %H:%M:%S UTC"))
    print(paint(flag, "CRITICAL" if stale else "OK"),
          f" | Last poll {end:%m-%d %H:%M:%S} UTC | Age {age}s")
    print(f"Last sample   {counts['OK']}/{len(nodes)} OK   {counts['WARNING']} warning   "
          f"{counts['CRITICAL']} critical   {counts['UNKNOWN']} unknown")
    print("-" * width)
    print("DEVICE     STATUS     CPU 5m   FREE MiB   LINK / POLL DETAILS")
    for host, row in nodes.items():
        s, detail = row["status"], row["detail"]
        m = re.fullmatch(r"\d+h CPU=\d+/\d+/(\d+)% ([\d.]+)MiB (.*)", detail)
        cpu, mem, info = (m[1]+"%", m[2], m[3]) if m else ("-", "-", detail)
        info = info.replace("WAN=1 ", "WAN UP ").replace("WAN=2 ", "WAN DOWN ")
        info = info.replace("Po1=1 ", "Po1 UP ").replace("Po1=2 ", "Po1 DOWN ")
        info = info.replace("members=1/1 ", "2 up ").replace("errors+", "E+").replace("discards+", "D+")
        print(f"{host:<10} {paint(s.ljust(10),s)} {cpu:>6}   {mem:>8}   {info[:width-42]}")
    print("-" * width)
    # Anchor on the most recent complete poll. Include gaps, even across UTC midnight.
    last = int(datetime.fromisoformat(report["start"]).timestamp() // 60)
    slots = ["-"] * 30
    for item in records("history", end):
        i = int(datetime.fromisoformat(item["start"]).timestamp() // 60) - last + 29
        if 0 <= i < 30:
            c = item["counts"]
            state = next((s for s in ("CRITICAL","UNKNOWN","WARNING") if c[s]), "OK")
            slots[i] = SYMBOL[state]
    print("30 min to last poll  " + "".join(slots) + "  oldest first")
    print(". OK   W warning   ! critical   ? unknown   - no sample")
    print(paint("STATUS CHANGES   /   TODAY + YESTERDAY UTC", "title"))
    events = list(records("alerts", now))
    for event in events[-3:]:
        print(event["time"][5:19].replace("T"," "), event["host"],
              event["previous"], "->", paint(event["status"],event["status"]))
    if not events:
        print("No recorded transitions")

def main():
    live = "--once" not in sys.argv and sys.stdout.isatty()
    while True:
        if live:
            print("\033[2J\033[H", end="")
        try:
            draw()
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print("Report unavailable. Check monitor output:", exc)
            if not live:
                return 1
        if not live:
            return 0
        sys.stdout.flush()
        time.sleep(10)

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print()
