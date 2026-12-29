import json, os, subprocess
from pathlib import Path
from monitor_rules import ROOT, severity, delta, link_status
from oids import WAN, PO, OIDS

LEVELS = ["OK", "WARNING", "UNKNOWN", "CRITICAL"]


def poll(d, old, new):
    host = d["hostname"]
    switch = d["role"] == "Switch"
    path = Path.home() / ".snmp"
    if d["profile"] != "default":
        path /= d["profile"]
    env = dict(os.environ, MIBS="", SNMPCONFPATH=str(path))
    oids = OIDS + (PO if switch else WAN)
    cmd = ["snmpget", "-v3", "-l", d["security"], "-Oqvt",
           "-t", "2", "-r", "1", d["ip"], *oids]
    raw = subprocess.check_output(cmd, env=env, text=True,
                                  timeout=10, stderr=subprocess.PIPE)
    name, *rows = raw.splitlines()
    if name.strip().strip('"') != host:
        return "UNKNOWN", "Hostname mismatch"
    ticks, short, minute, five, free, *link = map(int, rows)
    if min(map(int, rows)) < 0 or max(short, minute, five) > 100:
        raise ValueError
    mib = free / 1048576
    levels = [severity("cpu_percent", five), severity("free_memory_mib", mib)]
    info = f"{ticks//360000}h CPU={short}/{minute}/{five}% {mib:.1f}MiB "
    if switch:
        a, b, po, speed = link
        levels.append(link_status(po, speed, [a, b]))
        info += f"Po1={po} members={a}/{b} {speed}Mbps"
    else:
        wan, speed, di, ei, do, eo = link
        levels.append(link_status(wan, speed))
        info += f"WAN={wan} {speed}Mbps "
        now = [ticks, di, ei, do, eo]
        new[host] = now
        prev = old.get(host)
        if not prev or any(x < y for x, y in zip(now, prev)):
            info += "BASELINE"
        else:
            changes = [delta(y, x) for x, y in zip(now[1:], prev[1:])]
            drops, errors = sum(changes[::2]), sum(changes[1::2])
            levels += [severity("interface_errors_delta", errors),
                       severity("interface_discards_delta", drops)]
            info += f"errors+{errors} discards+{drops}"
    return max(levels, key=LEVELS.index), info
