# Dual-ISP failover in a simulated ground station

**Edilberto Rodriguez · Cisco Modeling Labs · Network operations**

I stopped the primary edge router and measured how long a monitoring client lost HTTP access to a remote application. The baseline interruption was **43.694 seconds**. After tuning failure detection, gateway takeover and BGP next-hop tracking, all three repeat trials recovered in **under five seconds**, averaging **3.016 seconds**. That cut the measured interruption by **93.1%**.

[Engineering report](docs/results.md) · [Six trial measurements](data/trials.csv) · [Analysis script](scripts/summarize.py)

![HTTP interruption fell from 43.694 s to 3.016 s and timeouts dropped from 29 to two per run](docs/images/http-recovery.png)

## Network architecture

MONITOR-02 probes APP-SERVER from VLAN 30 in AS 65001. Traffic normally crosses ISP-A (AS 65010) to the remote data center (AS 65030). ISP-B (AS 65020) provides the alternate path. INTERNET-NAT connects separately to the monitor’s second interface.

![Cisco CML topology showing the ground station, parallel ISP paths and remote data center](docs/images/01-network-topology.webp)

### Ground station redundancy

GS-EDGE1 normally owns the virtual gateway at `10.10.30.1`. If it fails, GS-EDGE2 takes over. Two EtherChannel members connect the switches so MONITOR-02 can reach the surviving router through GS-SW2.

<details>
<summary>Inspect ground station links and interfaces</summary>

![Two switch links on Ethernet0/2 and Ethernet0/3, separate edge uplinks and the inter-router link](docs/images/02-ground-station-redundancy.webp)

</details>

### Routing and forwarding

BFD detects loss of the OSPF neighbor. HSRP handles gateway takeover. GS-EDGE2 prefers the iBGP route through GS-EDGE1 with local preference 200 over its direct ISP-B route at 100. These captures show normal operation after restoration.

<details>
<summary>GS-EDGE2 · HSRP, BFD, OSPF and BGP sessions</summary>

![Four standby VLANs, BFD up, OSPF FULL and two BGP peers reporting prefixes](docs/images/04-routing-redundancy.png)

</details>

<details>
<summary>GS-EDGE2 · BGP path selection, routing table and CEF</summary>

![CEF resolves the preferred route via 10.254.1.1 on Ethernet0/1. The BGP next-hop trigger delay is one second.](docs/images/05-bgp-path-selection.webp)

</details>

## Infrastructure monitoring

My Python collector polls six devices once a minute using SNMPv3. It tracks CPU, free memory, WAN counter changes and EtherChannel health. A failed poll can reflect a management path interruption, so I used faster HTTP and ICMP probes to measure service recovery.

![SNMPv3 dashboard showing six healthy devices and recent GS-EDGE1 warning transitions](docs/images/03-snmpv3-dashboard.webp)

## How I isolated the delay

I stopped GS-EDGE1 in CML, checked connectivity through ISP-B, then restarted the router and verified the return to ISP-A. Each stage retained the previous changes. D, E1 and E2 each had one trial.

| Stage | Gateway reply gap | Server reply gap | HTTP interruption |
|---|---:|---:|---:|
| D · Baseline | 8.448 s | 43.907 s | 43.694 s |
| E1 · Add BFD to OSPF | 9.473 s | 9.458 s | 10.545 s |
| E2 · Tune VLAN 30 HSRP | 3.066 s | 6.347 s | 6.027 s |
| E3 · Tune BGP next-hop tracking, three-run mean | 3.155 s | 3.151 s | 3.016 s |

In E2 the server reply gap exceeded the gateway gap by **3.281 s**. That led me to reduce the IPv4 BGP next-hop trigger delay on GS-EDGE2 from five seconds to one. In E3 the gaps differed by at most 5 ms per trial. The independent probes cannot establish simultaneous recovery.

![Gateway and server ICMP reply gaps by stage showing a remaining delay in E2 and similar gap lengths in E3](docs/images/icmp-recovery.png)

## Failover timeline

In E3-R3 the first recovered HTTP request started **3.015 s** after the first failed request and roughly **126 seconds before iBGP hold expiry**. While the session was still established, BGP marked the preferred next hop inaccessible and CEF already pointed to ISP-B.

![E3-R3 events from BFD detection through gateway takeover, HTTP recovery, iBGP expiry and restoration](docs/images/failover-timeline.png)

### Evidence validation

Traceroutes show the first hop changing from `10.10.30.2` to `10.10.30.3` and back. Each E3 run recorded two HTTP timeouts during failover and none during observed failback.

<details>
<summary>E3-R3 · HTTP probes, traceroutes and SHA-256 verification</summary>

![Two timeouts followed by HTTP 200, ISP-A to ISP-B and back, with 29 evidence files verified](docs/images/06-failover-validation.png)

</details>

The collector combined six ICMP streams, HTTP checks, traceroute, centralized syslog and SNMPv3 polling. Local SHA-256 verification covered 87 evidence files across the three E3 runs and four collector scripts. This public summary excludes device exports, credentials and raw operational logs.

## Limitations and next tests

- A one-second HTTP timeout and roughly half a second between requests limit precision. ICMP sampled independently about every 250 ms.
- The tests cover simulated edge router outages. Repeating earlier stages would help quantify variability. Hardware testing would help assess how well these results transfer.
- DC-SW1 and APP-SERVER remain single points of failure. A future test could introduce a second data center switch and application instance.

## Recalculate the results

Run from this directory with Python 3.9 or later.

```sh
python3 scripts/summarize.py
```

The CSV contains measurements transcribed from the lab summaries. HTTP timing uses request start times from the first timeout to the first subsequent success. ICMP timing uses the gap between replies around the outage. The probe cadence limits precision. The report covers the sampling method, failback, SNMP warnings and remaining uncertainty.

## Run the [monitoring demo](monitoring/README.md)

On Linux with Python 3.10+, run these commands from the project directory. The demo uses synthetic SNMP replies and temporary storage. It needs no network connection or credentials.

```sh
python3 monitoring/scripts/monitor_rules.py
python3 monitoring/scripts/demo.py
```

Watch LAB-EDGE move from OK to WARNING and back to OK. A new WAN error triggers the warning. The cumulative counter stays at one in the third sample, so the error delta returns to zero. This explains how a router can recover its OK status while still showing historical errors.
