"""Run one monitoring cycle on Linux."""
import fcntl, json, os, subprocess
from datetime import datetime, timezone
from polling import ROOT, LEVELS, poll

def utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")

def main():
    os.umask(0o077)
    out = ROOT / "reports/snmp"
    for folder in ("history", "alerts"):
        (out / folder).mkdir(parents=True, exist_ok=True)
    with (out / ".monitor.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(utc(), "Skipped overlapping cycle")
            return
        collect(out)

def collect(out):
    start = utc()
    latest = out / "latest.json"
    old = json.loads(latest.read_text()) if latest.exists() else {}
    inventory = json.loads((ROOT / "config/devices.json").read_text())["devices"]
    if not inventory or len({d["hostname"] for d in inventory}) != len(inventory):
        raise ValueError("Empty inventory or duplicate hostname")
    devices, counters, events = {}, {}, []
    counts = dict.fromkeys(LEVELS, 0)
    print(start, "UTC | Infrastructure monitor")
    for d in inventory:
        host = d["hostname"]
        try:
            status, detail = poll(d, old.get("counters", {}), counters)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            status, detail = "CRITICAL", "SNMP poll failed"
        except ValueError:
            status, detail = "UNKNOWN", "Missing or invalid metric"
        row = dict(time=utc(), status=status, detail=detail)
        devices[host] = row
        counts[status] += 1
        previous = old.get("devices", {}).get(host, {}).get("status")
        if status != previous and (previous or status != "OK"):
            events.append(dict(host=host, previous=previous or "INITIAL", **row))
        print(f"{host:<10} {status:<9} {detail}", flush=True)
    report = dict(start=start, end=utc(), counts=counts, devices=devices,
                  counters=counters, transitions=events)
    for folder, rows in (("history", [report]), ("alerts", events)):
        with (out / folder / (start[:10] + ".jsonl")).open("a") as log:
            for row in rows:
                print(json.dumps(row), file=log)
    temp = latest.with_suffix(".tmp")
    temp.write_text(json.dumps(report, indent=2) + "\n")
    temp.replace(latest)
    print(f"Healthy {counts['OK']}/{len(devices)} | Transitions {len(events)}")

if __name__ == "__main__":
    main()
