# Paired Qwen4 RDMA evidence

The two Macs served Qwen4 with MTP depth 4 through the llama.cpp RPC layer split. The server allocated a single 131,072-token slot. The primary log recorded 38 successful handshakes with RPC protocol version `11.0.0` and transport `RDMA`. The worker log recorded 39 Apple RDMA/UC activations and 39 client connections identified as `RDMA`. The negotiated MTU was 4,096 bytes, with a receive depth of 16. The worker’s startup banner described TCP with RDMA auto-negotiation enabled. The connection records identify the selected transport for the measured run.

Live allocations below come from the primary log after model initialization. The target offloaded 42 of 42 layers to the GPUs. The worker column is the RPC Metal device reported by the primary.

| Allocation | Format | Primary Metal | Worker Metal |
|---|---|---:|---:|
| Model buffer | GGUF | 12,347.43 MiB | 10,943.24 MiB |
| Target key/value cache | `q8_0` | 680.00 MiB | 680.00 MiB |
| Target indexer cache | `q8_0` | 170.00 MiB | 170.00 MiB |
| Target recurrent state | | 33.16 MiB | 38.33 MiB |
| MTP draft key/value cache | `f16` | 256.00 MiB | — |
| MTP draft indexer cache | `f16` | 64.00 MiB | — |

The requests at 669, 61,809, and 124,511 input tokens each retrieved all three synthetic markers and generated 128 output tokens. [Paired throughput and recall samples](paired-qwen4-rdma.json)
