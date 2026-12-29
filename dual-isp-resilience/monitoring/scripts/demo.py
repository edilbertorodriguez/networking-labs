"""Exercise the collector and dashboard without network access or persistent state."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import subprocess

import dashboard
import monitor

def sample(cmd, **kwargs):
    if "192.0.2.10" in cmd:
        return f"LAB-EDGE\n360000\n1\n2\n3\n536870912\n1\n10\n0\n{errors}\n0\n0\n"
    return "LAB-SW\n360000\n1\n2\n3\n536870912\n1\n1\n1\n20\n"

with TemporaryDirectory() as folder, patch.object(subprocess, "check_output", sample):
    base = Path(folder)
    (base / "config").mkdir()
    example = monitor.ROOT / "config/devices.example.json"
    (base / "config/devices.json").write_bytes(example.read_bytes())
    monitor.ROOT = base
    dashboard.DATA = base / "reports/snmp"
    for errors, expected in [(0, "OK"), (1, "WARNING"), (1, "OK")]:
        monitor.main()
        report = json.loads((dashboard.DATA / "latest.json").read_text())
        assert report["devices"]["LAB-EDGE"]["status"] == expected
        assert report["devices"]["LAB-SW"]["status"] == "OK"
    dashboard.draw()
