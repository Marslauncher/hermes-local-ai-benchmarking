# Paired Qwen4 transport evidence

Selected transport and allocation fields from the client-side server logs. Private host addresses, local paths and incidental log lines were removed. The throughput and draft counters are in the separately published JSON samples.

| Run | Negotiated transport | Local Metal model buffer | Worker Metal model buffer |
|---|---|---:|---:|
| Qwen4 layer split | RDMA | 11,781.05 MiB | 10,943.24 MiB |
| Forced TCP control | TCP | 11,781.05 MiB | 10,943.24 MiB |
| Qwen4 MTP4 layer split | RDMA | 12,347.43 MiB | 10,943.24 MiB |

[RDMA samples](rdma.json) · [TCP control](tcp.json) · [RDMA MTP4 samples](split-rdma-mtp4.json)
