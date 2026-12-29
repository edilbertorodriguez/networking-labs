# Restoring HTTP service after a primary edge router outage

**Cisco CML · December 24–29, 2026 · Six controlled outages**

Stopping GS-EDGE1 interrupted HTTP probes for 43.694 seconds in the baseline run. After three configuration changes, the same test averaged **3.016 seconds** across three trials, a **93.1% reduction**. All three met the five-second target. Each lost two HTTP requests during failover and none during observed failback.

## Test design

MONITOR-02 on VLAN 30 used the HSRP gateway 10.10.30.1 to reach the health endpoint at 172.16.100.10:8080. GS-EDGE1 normally owned the gateway and used ISP-A. GS-EDGE2 preferred the path through GS-EDGE1 with local preference 200 and retained a direct ISP-B path at 100.

Each test stopped the primary router in CML and then restarted it. Changes accumulated across stages.

| Stage | Change | HTTP interruption | Timeouts |
|---|---|---:|---:|
| D | Baseline with WAN BFD | 43.694 s | 29 |
| E1 | Enable OSPF BFD on the inter-router link, 300 ms echo interval and multiplier 3 | 10.545 s | 7 |
| E2 | Change VLAN 30 HSRP hello/hold from 3/10 to 1/3 seconds on both routers | 6.027 s | 4 |
| E3 | Reduce IPv4 BGP next-hop trigger delay from 5 to 1 second on GS-EDGE2 only | 3.016 s mean | 2 per trial |

## What changed in forwarding

In E2, the gateway reply gap was 3.066 seconds while the server gap was 6.347 seconds. That difference motivated a test of the five-second next-hop tracking delay. After tuning, the gateway and server gaps differed by at most 5 ms in each run. The probes ran independently, so similar gap lengths do not establish simultaneous recovery.

| E3 trial | Gateway reply gap | Server reply gap | First failed to first recovered HTTP probe | Gap between successful HTTP probes |
|---|---:|---:|---:|---:|
| R1 | 3.329 s | 3.325 s | 3.012 s | 3.524 s |
| R2 | 3.072 s | 3.067 s | 3.022 s | 3.532 s |
| R3 | 3.064 s | 3.062 s | 3.015 s | 3.524 s |
| Mean | 3.155 s | 3.151 s | 3.016 s | 3.527 s |

R3 captured the distinction between losing a next hop and losing a BGP session. GS-EDGE2 still held the preferred route through 10.255.1.1 but marked that next hop inaccessible. BGP selected 198.51.100.2, and both the routing table and CEF showed ISP-B via Ethernet0/2. The backup remained installed after the iBGP session expired.

| R3 event on December 29 | UTC |
|---|---|
| First failed HTTP request started | 21:01:01.699 |
| GS-EDGE2 recorded BFD echo failure and OSPF adjacency loss | 21:01:02.418 |
| GS-EDGE2 took over VLAN 30 | 21:01:04.370 |
| First recovered HTTP request started | 21:01:04.714 |
| iBGP hold timer expired | 21:03:10.907 |
| OSPF returned to FULL | 21:14:45.556 |
| iBGP reestablished | 21:14:46.474 |
| GS-EDGE2 relinquished VLAN 30 | 21:14:53.592 |

HTTP recovered roughly 126 seconds before iBGP expiration. Traceroute confirmed the shift from ISP-A to ISP-B and back. The virtual gateway MAC remained unchanged.

## Measurement limits

The collector logged request start times on MONITOR-02. HTTP interruption runs from the start of the first failed request to the start of the next successful request. Each timeout consumed about one second, followed by a 0.5-second pause. Two consecutive timeouts therefore produce a measurement near three seconds. The 10 ms spread across trials largely reflects the probe schedule. ICMP sampled independently about every 250 ms and corroborated the recovery interval.

The three 30-minute E3 runs recorded 10,563 successful HTTP probes out of 10,569, 90 SNMP polling cycles and 531 traceroutes. Probe success describes these test windows only. Device timestamps have clock uncertainty, and snapshots do not establish the exact CEF installation time. D, E1 and E2 each ran once. The sequence supports the proposed mechanism but cannot isolate every source of variation.

## Operational follow-up

R3 recorded one failed GS-SW1 SNMP poll near VLAN 99 takeover. The next poll succeeded. The data cannot establish a switch outage. GS-EDGE1 later reported four output errors and four collisions on Ethernet0/2. Its two WAN warnings cleared by 21:26:01 UTC. Six EXCESSCOLL messages appeared across GS-SW1, GS-SW2 and GS-EDGE1. No additional HTTP timeouts were recorded. Monitor counter deltas on both ends of the affected links and compare interface settings if errors recur.

At 21:33:02 UTC all six monitored devices reported OK. The final health request returned HTTP 200 in 4.239 ms.
