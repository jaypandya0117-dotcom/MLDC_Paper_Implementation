Multi-Layered Distributed Computing Framework (MLDC)
Implementation of the IEEE TVT 2024 paper:
“A Multi-Layered Distributed Computing Framework for Enhanced Edge Computing”
Overview
Traditional distributed computing systems typically use a master-worker architecture, where the master node can only offload tasks to directly connected workers.
This project implements a multi-hop distributed computing framework that allows task offloading beyond one-hop neighbors by constructing a shortest-path tree and scheduling tasks across multiple layers of workers.
The implementation demonstrates how multi-hop resource sharing can significantly improve computation performance compared to traditional one-hop approaches.
________________________________________
Implemented Components
•	Multi-hop task offloading
•	Dijkstra shortest-path tree construction
•	Relay-worker architecture
•	TCP socket communication
•	Task allocation using KKT-based optimization
•	Task scheduling and order optimization
•	Experimental evaluation on a real 3-node cluster
________________________________________
System Architecture
PC0 (Master)
   |
   v
PC1 (Worker + Relay)
   |
   v
PC2 (Worker)
•	PC0 generates and distributes computation tasks.
•	PC1 acts as both a worker and relay node.
•	PC2 receives tasks through PC1 using multi-hop offloading.
________________________________________
Technologies Used
•	Python 3
•	TCP Socket Programming
•	Dijkstra’s Shortest Path Algorithm
•	Distributed Computing
•	Edge Computing Concepts
________________________________________
Experimental Results
Method	Completion Time
Traditional One-Hop Computing	28.2874 s
MLDC Framework	11.3649 s
Performance Improvement
59.82% faster than the traditional one-hop approach
________________________________________
Scheduling Optimization
Two scheduling orders were evaluated:
Order	Cost (J)
PC1 → PC2	15.474407
PC2 → PC1	11.766860
The framework correctly selected:
PC2 first → PC1 second
which produced the minimum execution cost.
________________________________________
Screenshots
Experimental Results
 <img width="1029" height="592" alt="image" src="https://github.com/user-attachments/assets/d4d49289-9f35-43ac-8ed2-4a799c7cd198" />
 <img width="1020" height="587" alt="image" src="https://github.com/user-attachments/assets/e08b0353-f671-422f-b2aa-617845406f14" />
________________________________________
How to Run
Start worker nodes:
python3 worker_pc2.py
python3 worker_relay_pc1.py
Start master node:
python3 master_pc0.py
________________________________________
Reference
Ke Ma and Junfei Xie,
A Multi-Layered Distributed Computing Framework for Enhanced Edge Computing
IEEE Transactions on Vehicular Technology, 2024.
