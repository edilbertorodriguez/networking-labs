"""Lab alert rules. Run directly for offline threshold tests."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIMITS = json.loads((ROOT / "config/thresholds.json").read_text())


def severity(metric, value):
    if value is None or value < 0:
        return "UNKNOWN"
    limits = LIMITS[metric]
    low = metric == "free_memory_mib"
    for level in ("critical", "warning"):
        limit = limits[level]
        if (value <= limit if low else value >= limit):
            return level.upper()
    return "OK"


def delta(previous, current, reset=False):
    if reset or previous is None or current is None or current < previous:
        return None
    return current - previous


def link_status(state, speed, members=None):
    if state in (2, 6, 7):
        return "CRITICAL"
    if state != 1 or not speed or speed < 0:
        return "UNKNOWN"
    key = "wan" if members is None else "etherchannel"
    limits = LIMITS[key]
    if members is not None:
        if len(members) != limits["expected_members"]:
            return "UNKNOWN"
        if any(m in (2, 6, 7) for m in members):
            return "WARNING"
        if any(m != 1 for m in members):
            return "UNKNOWN"
    return "WARNING" if speed < limits["expected_speed_mbps"] else "OK"


if __name__ == "__main__":
    cases = [
        ("CPU 70%", severity("cpu_percent", 70), "WARNING"),
        ("Free 100 MiB", severity("free_memory_mib", 100), "CRITICAL"),
        ("First sample", delta(None, 1), None),
        ("Old error", severity("interface_errors_delta", delta(1, 1)), "OK"),
        ("New error", severity("interface_errors_delta", delta(1, 2)), "WARNING"),
        ("50 discards", severity("interface_discards_delta", 50), "CRITICAL"),
        ("Counter reset", delta(9, 0), None),
        ("Reboot", delta(1, 5, reset=True), None),
        ("WAN down", link_status(2, 0), "CRITICAL"),
        ("Po1 healthy", link_status(1, 20, [1, 1]), "OK"),
        ("Member down", link_status(1, 10, [1, 2]), "WARNING"),
        ("Po1 down", link_status(2, 0, [2, 2]), "CRITICAL"),
        ("Missing state", link_status(None, 10), "UNKNOWN"),
    ]
    for label, result, expected in cases:
        if result != expected:
            raise SystemExit(f"FAIL {label}: got {result}, expected {expected}")
        print(f"{label:18} {result if result is not None else 'BASELINE'}")
    print(f"PASS: {len(cases)}/{len(cases)} checks")
