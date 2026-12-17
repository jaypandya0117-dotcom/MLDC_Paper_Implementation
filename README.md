# Multi-Layered Distributed Computing Framework (MLDC)

A Python implementation of selected algorithms from *A Multi-Layered Distributed Computing Framework for Enhanced Edge Computing* by Ke Ma and Junfei Xie (IEEE Transactions on Vehicular Technology, 2024), evaluated as a distributed computing course project.

## Overview

In a one-hop master–worker setup, only directly connected workers participate. This prototype explores using a relay worker to offload tasks to a second-hop worker while accounting for link rates, computation capacity and shared-channel scheduling.

### Implemented components

- Dijkstra shortest-path tree construction using inverse link rates as edge weights.
- KKT-based task partitioning using the paper-inspired computation and communication cost coefficients.
- Exhaustive comparison of two worker offloading orders under a modeled time/energy objective.
- TCP socket communication, FIFO task processing at the relay worker and result forwarding.
- Concurrent local computation, worker execution and result collection across three nodes.

## System architecture

```mermaid
flowchart LR
    M["PC0: Master / task partition, scheduling, local compute"]
    R["PC1: Worker / relay / FIFO queue"]
    W["PC2: Worker / local compute"]
    M -->|"Task descriptors · TCP 9000"| R
    R -->|"Forward PC2 task · TCP 9000"| W
    W -->|"Result · TCP 9005"| R
    R -->|"PC1 result · TCP 9002"| M
    R -->|"Relayed PC2 result · TCP 9003"| M
```

The master determines allocation and scheduling, sends serialized task descriptors to PC1 and computes its own partition. PC1 processes its task queue and forwards PC2's task and result. All three nodes execute a synthetic NumPy matrix-multiplication workload sized according to their allocated partition. Modeled workload size is not a measurement of bytes actually transferred.

| File | Role |
| --- | --- |
| [master_pc0.py](master_pc0.py) | Routing tree, allocation, order search, dispatch, local computation and timing |
| [worker_relay_pc1.py](worker_relay_pc1.py) | FIFO queue, local computation and task/result forwarding |
| [worker_pc2.py](worker_pc2.py) | Receives task from relay, computes it and returns its result |

## Recorded experiment

The original project documentation records the following wall-clock measurements on a three-node setup:

| Method | Completion time |
| --- | ---: |
| Traditional one-hop computing | 28.2874 s |
| Multi-layer offloading (MLDC) | 11.3649 s |

**59.82% lower completion time** in this recorded comparison (approximately 2.49× speedup). This is specific to the original workload and test setup, not a general performance guarantee. The repository contains the multi-hop implementation, not a separate one-hop benchmark script or repeated-run logs.

### Scheduling comparison

The master compares both worker permutations using the modeled maximum weighted time/energy cost, J.

| Worker order | Recorded objective (J) |
| --- | ---: |
| PC1 → PC2 | 15.474407 |
| PC2 → PC1 | 11.766860 |

PC2 first, PC1 second was selected for this experiment. These values are modeled objective values, not wall-clock seconds.

### Original experiment screenshots

<img width="1029" alt="Original experimental result screenshot 1" src="https://github.com/user-attachments/assets/d4d49289-9f35-43ac-8ed2-4a799c7cd198" />

<img width="1020" alt="Original experimental result screenshot 2" src="https://github.com/user-attachments/assets/e08b0353-f671-422f-b2aa-617845406f14" />

## Running the prototype

### Prerequisites

- Three machines configured in the master–relay–worker topology above with network connectivity for the indicated routes.
- Python 3 and NumPy on each machine.
- A trusted, isolated network suitable for this research prototype.

Install NumPy on each machine:

```bash
python -m pip install numpy
```

The published scripts contain address placeholders and undefined link-rate variables. Before running, replace host/IP placeholders with appropriate quoted addresses and define positive numerical `R_01` and `R_12` in `master_pc0.py` using the units expected by its model (GB/s, as indicated by its Mbps conversion). Configure the following connections:

| Receiving node | TCP port | Purpose |
| --- | ---: | --- |
| PC1 | 9000 | Task reception from master |
| PC2 | 9000 | Task reception from PC1 |
| PC1 | 9005 | Result reception from PC2 |
| PC0 | 9002 / 9003 | PC1 / relayed PC2 results |

The master's preliminary connectivity probe opens and closes a connection without a serialized payload. The current receivers deserialize bytes directly, so the probe can trigger an empty-payload error. Disable that probe locally or update the receivers to ignore empty connections before running.

Start each script on its respective machine in this order:

```bash
# PC2 — second-hop worker
python worker_pc2.py

# PC1 — worker/relay
python worker_relay_pc1.py

# PC0 — master
python master_pc0.py
```

The master prints the routing tree, partition sizes, scheduling objective comparison, worker result timings and observed wall-clock completion time. Workers continue listening until stopped.

## Scope and limitations

- Fixed three-node topology with explicit addresses and modeled hardware/link parameters.
- Synthetic matrix computation and small task descriptors, rather than transferring gigabytes of input data.
- No authentication, transport encryption, automatic discovery, fault-tolerant scheduling or general deployment tooling.
- The scripts deserialize network data using Python `pickle`. Use only on a trusted isolated network; do not expose listeners to untrusted clients.
- Local configuration and the connectivity-probe issue need attention before reproduction. The historical benchmark has not been independently rerun for this README.

## Reference

Ke Ma and Junfei Xie, *A Multi-Layered Distributed Computing Framework for Enhanced Edge Computing*, IEEE Transactions on Vehicular Technology, 2024.
