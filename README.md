# Networking Labs

This portfolio documents how I test routing behavior,
troubleshoot connectivity, and verify network changes using router output,
client tests, and packet captures.

| Lab | What I verified |
| --- | --- |
| [Ground-site failover with OSPF](./ground-site-failover/) | Traced traffic through a backup router after the primary OSPF adjacency dropped, then confirmed that traffic returned to the preferred path after recovery. |
| [Dual-ISP resilience with BGP and HSRP](./dual-isp-resilience/) | Reduced the measured HTTP interruption after a primary router outage from 43.694 s to an average of 3.016 s across three optimized trials. Verified failover and recovery with HTTP probes, traceroute, SNMPv3 and syslog. |
