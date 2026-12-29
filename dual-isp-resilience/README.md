# Dual-ISP failover in a simulated ground station

**Edilberto Rodriguez · Cisco Modeling Labs · Network operations**

I stopped the primary edge router and measured how long a monitoring client lost HTTP access to a remote application. The baseline interruption was **43.694 seconds**. After tuning failure detection, gateway takeover and BGP next-hop tracking, all three repeat trials recovered in **under five seconds**, averaging **3.016 seconds**.

[Engineering report](docs/results.md) · [Six trial measurements](data/trials.csv) · [Analysis script](scripts/summarize.py)

## Logical topology

The diagram groups each provider network and omits individual switching links. The ground station uses AS 65001 and the data center uses AS 65030.

```mermaid
flowchart TB
    M[MONITOR-02] --> V[VLAN 30 HSRP gateway]
    V -->|Primary| G1[GS-EDGE1]
    V -->|Backup| G2[GS-EDGE2]
    G1 <-->|OSPF and iBGP| G2
    G1 --> A[ISP-A AS 65010] --> D1[DC-EDGE1]
    G2 --> B[ISP-B AS 65020] --> D2[DC-EDGE2]
    D1 <-->|iBGP| D2
    D1 --> S[APP-SERVER]
    D2 --> S
```

## How I isolated the delay

| Stage | Gateway reply gap | Server reply gap | HTTP interruption |
|---|---:|---:|---:|
| D · Baseline | 8.448 s | 43.907 s | 43.694 s |
| E1 · Add BFD to OSPF | 9.473 s | 9.458 s | 10.545 s |
| E2 · Tune VLAN 30 HSRP | 3.066 s | 6.347 s | 6.027 s |
| E3 · Tune BGP next-hop tracking, three-run mean | 3.155 s | 3.151 s | 3.016 s |

In E2, the gateway came back about three seconds before the server. I reduced the IPv4 next-hop trigger delay on GS-EDGE2 from five seconds to one. In R3, the BGP table still contained the preferred path but marked its next hop inaccessible. CEF already pointed to ISP-B. The client recovered about 126 seconds before the iBGP hold timer expired.

## Recalculate the results

Run from this directory with Python 3.9 or later.

```sh
python3 scripts/summarize.py
```

The CSV contains measurements transcribed from the lab summaries. HTTP timing uses request start times from the first timeout to the first subsequent success. ICMP timing uses the gap between replies around the outage. The probe cadence limits precision. The report covers the sampling method, failback, SNMP warnings and remaining uncertainty.

## Evidence scope

The collector combined six ICMP streams, HTTP checks, traceroute, centralized syslog and SNMPv3 polling. Local SHA-256 verification covered 87 evidence files across the three E3 runs and four collector scripts. This public summary excludes device exports, credentials and raw operational logs.

## Run the [monitoring demo](monitoring/README.md)

On Linux with Python 3.10+, run these commands from the project directory. The demo uses synthetic SNMP replies and temporary storage. It needs no network connection or credentials.

```sh
python3 monitoring/scripts/monitor_rules.py
python3 monitoring/scripts/demo.py
```

Watch LAB-EDGE move from OK to WARNING and back to OK. A new WAN error triggers the warning. The cumulative counter stays at one in the third sample, so the error delta returns to zero. This explains how a router can recover its OK status while still showing historical errors.
