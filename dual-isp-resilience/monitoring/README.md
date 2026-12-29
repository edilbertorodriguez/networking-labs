# SNMPv3 monitoring for a dual-ISP lab

This standalone adaptation reproduces the lab polling logic with synthetic devices. The live cron entry runs infrastructure_monitor_v5.py once per minute. This example extracts shared OIDs from v2 and v3, the polling function from v4, and the scheduler entry point from v5. The sample thresholds and interface indexes need local review. Keep this directory separate from the live installation.

## Offline demonstration

On Linux with Python 3.10 or later, run from this directory.

```bash
python3 scripts/monitor_rules.py
python3 scripts/demo.py
```

The demo replaces snmpget with synthetic replies and uses temporary storage. Three back-to-back cycles show a healthy baseline, a warning for a new WAN error, and recovery when the counter stops increasing. They share a dashboard minute. The rules test covers CPU, memory, counter resets, link state and member loss.

## Components

- monitor.py runs one cycle, skips overlapping runs with a file lock, writes history and alert transitions, and atomically replaces the latest JSON snapshot.
- polling.py calls Net-SNMP and checks device identity, CPU, memory and link metrics. A failed request alone cannot distinguish a device outage from a management-path failure.
- oids.py assumes Cisco lab metrics, router WAN ifIndex 3 and switch members 3 and 4 with aggregate 10. Verify these mappings and units per platform.
- monitor_rules.py reads config/thresholds.json. The values match the lab configuration.
- dashboard.py reads the reports. Use --once for a snapshot.

## Optional live use

Use a separate authorized test environment with Net-SNMP snmpget installed. Copy config/devices.example.json to config/devices.json and replace the examples with trusted inventory. Use the exact role Switch for switches and Router for routers. The default profile uses the user's private ~/.snmp directory. Named profiles select subdirectories. Keep authentication and privacy credentials outside the repository. Review thresholds, device names, interface indexes and security levels before running python3 scripts/monitor.py. Read the result with python3 scripts/dashboard.py --once. The included demonstration does not verify live SNMP interoperability.
