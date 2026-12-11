# Ground-site failover with OSPF

**Edilberto Rodriguez · Network operations lab**

I tested whether an operations client could still reach a simulated ground-site server after R1 lost its direct OSPF adjacency with R2. R1 switched to the backup transit router, R3, and the client reached the same server over one additional hop. After the adjacency returned, R1 selected the direct path again.

![Lab topology showing the operations client, R1, R2, R3 and the ground-site server](images/topology.webp)

## Results at a glance

| Stage | R1 next hop toward 172.16.8.0/24 | OSPF cost | Client observation |
| --- | --- | ---: | --- |
| 1 · Baseline | 10.0.12.2 via Ethernet0/1 (R2) | 20 | Server at hop 3, 10/10 ping replies |
| 2 · Failover | 10.0.13.2 via Ethernet0/2 (R3) | 110 | Server at hop 4 via R3 and R2 |
| 3 · Recovery | 10.0.12.2 via Ethernet0/1 (R2) | 20 | Server at hop 3, 10/10 ping replies |

## Stage 1 · Establish the baseline

On R1, `show ip ospf neighbor` showed FULL adjacencies with R2 (2.2.2.2) and R3 (3.3.3.3). With both available, `show ip route 172.16.8.20` selected R2 for the server subnet.

![R1 baseline neighbors and route with metric 20](images/baseline-route.webp)

From the operations client, traceroute reached the server through 192.168.10.1 (R1) and 10.0.12.2 (R2). All ten pings returned, with an average round-trip time of 1.321 ms.

![Baseline client ping statistics and three-hop traceroute](images/baseline-client.png)

I also compared an ICMP echo request on either side of R1 in Wireshark. The IPv4 endpoints (192.168.10.10 and 172.16.8.20) and identification (0x270c) matched across captures. The Ethernet addresses changed and the TTL decreased from 64 to 63, showing R1 forwarding the packet.

![Side-by-side Wireshark captures showing the same echo request before and after R1](images/packet-comparison.webp)

## Stage 2 · Verify forwarding over the backup path

R1’s neighbor table now listed only R3 in FULL state. R1 installed the intra-area OSPF route through 10.0.13.2 at cost 110. The same console capture also records a successful 5/5 ping to R2’s 10.0.12.2 address. That ping establishes IP reachability to the address. The neighbor table is the evidence that the direct OSPF adjacency was absent.

![R1 ping to R2, remaining R3 adjacency and backup route](images/failover-route.webp)

The client traceroute confirmed the forwarding path independently. After R1, it reached 10.0.13.2 (R3), then 10.0.23.2 (R2), then the server at 172.16.8.20.

![Four-hop client traceroute through the backup transit router](images/failover-client.png)

## Stage 3 · Confirm return to the preferred path

R2 reappeared as a FULL neighbor while R3 remained FULL. R1 selected 10.0.12.2 on Ethernet0/1 again, and the route cost returned to 20.

![Restored OSPF adjacencies and lower-cost route on R1](images/restored-route.webp)

The client traceroute again reached the server at hop 3 via R2. A ten-packet ping recorded 0% loss and a 1.238 ms average round-trip time.

![Recovery traceroute and ten successful ping replies](images/restored-client.webp)

## What the test established

The routing table identified the selected next hop in each stage, and client traceroutes confirmed that traffic followed it. The ping samples measured reachability before and after failover. Quantifying convergence time or packet loss during the transition would require a timestamped probe spanning the adjacency change.
