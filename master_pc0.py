import socket, time, math, itertools, numpy as np, pickle, threading

print("="*55, flush=True)
print("master_pc0.py starting...", flush=True)
print("="*55, flush=True)

# ── IPs ───────────
PC1_IP    = '<PC1_IP>'
PC2_IP    = '<PC2_IP>'
MASTER_IP = '<MASTER_IP>'

# ── Paper parameters ──────────────────────────────────────
PCS = {
    0: {'f': 3.6e9, 'gamma': 1e-26, 'e': 1.0},
    1: {'f': 2.4e9, 'gamma': 1e-26, 'e': 1.0},
    2: {'f': 1.8e9, 'gamma': 1e-26, 'e': 1.0},
}
R   = {(0,1): R_01, (1,2): R_12}
b   = 1e6
w1  = 0.5
w2  = 0.05
Y   = 1.0    # GB

# ══════════════════════════════════════════════════════════
# STEP 0 — Connectivity check
# ══════════════════════════════════════════════════════════
print("\nSTEP 0: Checking connectivity...", flush=True)
for name, ip, port in [('PC-1', PC1_IP, 9000), ('PC-2 via PC-1', PC2_IP, 9000)]:
    # just check if port is reachable
    try:
        t = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        t.settimeout(3)
        t.connect((ip, port))
        t.close()
        print(f"  {name} ({ip}:{port}) — REACHABLE", flush=True)
    except Exception as ex:
        print(f"  {name} ({ip}:{port}) — NOT REACHABLE: {ex}", flush=True)
        print(f"  Make sure worker script is running on {name} first!", flush=True)

# ══════════════════════════════════════════════════════════
# STEP 1 — Dijkstra's shortest-path tree
# ══════════════════════════════════════════════════════════
print("\n" + "="*55, flush=True)
print("STEP 1: Dijkstra shortest-path tree (paper Sec. IV-A)", flush=True)
print("="*55, flush=True)

def dijkstra():
    dist = {0: 0.0}
    prev = {}
    unvisited = set(PCS.keys())
    while unvisited:
        u = min(unvisited, key=lambda x: dist.get(x, math.inf))
        unvisited.remove(u)
        for (i, j), r in R.items():
            if i == u and j in unvisited:
                d = dist[u] + 1.0 / r
                if d < dist.get(j, math.inf):
                    dist[j] = d
                    prev[j] = u
    return prev

tree = dijkstra()
print(f"  R_01 = {R_01*8000:.1f} Mbps  →  weight = {1/R_01:.2f}", flush=True)
print(f"  R_12 = {R_12*8000:.1f} Mbps  →  weight = {1/R_12:.2f}", flush=True)
print(f"  Tree (child→parent) : {tree}", flush=True)
print(f"  PC-2 path: PC-2 → PC-1 → PC-0  (H=2, multi-hop)", flush=True)

# ══════════════════════════════════════════════════════════
# STEP 2 — KKT optimal allocation
# ══════════════════════════════════════════════════════════
print("\n" + "="*55, flush=True)
print("STEP 2: KKT optimal allocation y* (paper eq. 11)", flush=True)
print("="*55, flush=True)

def path_rates(node):
    rates, n = [], node
    while n in tree:
        p = tree[n]
        rates.insert(0, R[(p, n)])
        n = p
    return rates

def cost_coeff(i):
    if i == 0:
        return w1*b/PCS[0]['f'] + w2*PCS[0]['gamma']*b*PCS[0]['f']**2
    rates = path_rates(i)
    tc = w1*(b/PCS[i]['f'] + sum(1/r for r in rates))
    ec = w2*(PCS[i]['gamma']*b*PCS[i]['f']**2 + PCS[i]['e']*sum(1/r for r in rates))
    return tc + ec

a       = {i: cost_coeff(i) for i in PCS}
inv_sum = sum(1.0/a[i] for i in PCS)
y_star  = {i: Y/(a[i]*inv_sum) for i in PCS}

for i in PCS:
    print(f"  PC-{i}: a={a[i]:.6f}  y*={y_star[i]:.4f} GB  ({y_star[i]/Y*100:.1f}%)", flush=True)
print(f"  Sum check: {sum(y_star.values()):.6f} GB  (must = {Y})", flush=True)

# ══════════════════════════════════════════════════════════
# STEP 3 — Offloading order search
# ══════════════════════════════════════════════════════════
print("\n" + "="*55, flush=True)
print("STEP 3: Order search — all 2! permutations (CMO)", flush=True)
print("  PC-1 and PC-2 share the PC0→PC1 channel (FIFO queue)", flush=True)
print("="*55, flush=True)

def T_wait(node, order):
    B_i = [j for j in [1,2] if order.index(j) < order.index(node)]
    wait = 0.0
    for j in B_i:
        pj     = path_rates(j)
        shared = min(len(path_rates(node)), len(pj))
        wait  += sum(y_star[j]/pj[k] for k in range(shared))
    return wait

def T_total(i, order):
    rates    = path_rates(i)
    T_tr     = sum(y_star[i]/r for r in rates)
    T_wt     = T_wait(i, order) if i != 0 else 0.0
    T_cp     = y_star[i]*b/PCS[i]['f']
    return T_tr + T_wt + T_cp

def E_total(i):
    rates  = path_rates(i)
    E_comp = PCS[i]['gamma']*y_star[i]*b*PCS[i]['f']**2
    E_comm = PCS[i]['e']*sum(y_star[i]/r for r in rates) if i!=0 else 0.0
    return E_comp + E_comm

def J_obj(order):
    return max(w1*T_total(i,order)+w2*E_total(i) for i in PCS)

best_J, best_order = math.inf, None
for perm in itertools.permutations([1,2]):
    order = list(perm)
    J     = J_obj(order)
    T1    = T_total(1, order)
    T2    = T_total(2, order)
    marker = " ← OPTIMAL" if J < best_J else ""
    print(f"  Order PC-{perm[0]} first, PC-{perm[1]} second:", flush=True)
    print(f"    T_total PC-1={T1:.6f}s  T_total PC-2={T2:.6f}s  J={J:.6f}{marker}", flush=True)
    if J < best_J:
        best_J     = J
        best_order = order

print(f"\n  Optimal order o* = PC-{best_order[0]} first, PC-{best_order[1]} second", flush=True)
print(f"  J* = {best_J:.6f}", flush=True)
print(f"\n  Theorem 2 — Proportionality check:", flush=True)
print(f"  For Y=2 GB (no re-solve): y*_0={y_star[0]*2:.4f}, y*_1={y_star[1]*2:.4f}, y*_2={y_star[2]*2:.4f}", flush=True)

# ══════════════════════════════════════════════════════════
# STEP 4 — Send subtasks in optimal order
# ══════════════════════════════════════════════════════════
print("\n" + "="*55, flush=True)
print("STEP 4: Sending subtasks in optimal order o*", flush=True)
print("="*55, flush=True)

results = {}

def listen_for_result(port, label):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        srv.bind(('0.0.0.0', port))
        srv.listen(1)
        srv.settimeout(120)
        print(f"  [Listener] Waiting for {label} result on port {port}...", flush=True)
        conn, _ = srv.accept()
        raw = b''
        while True:
            p = conn.recv(65536)
            if not p: break
            raw += p
        conn.close()
        results[label] = pickle.loads(raw)
        print(f"  [Listener] Got result from {label}!", flush=True)
    except Exception as ex:
        print(f"  [Listener] ERROR on port {port} for {label}: {ex}", flush=True)
    finally:
        srv.close()

def send_task(ip, port, payload, label):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(10)
        s.connect((ip, port))
        s.sendall(pickle.dumps(payload))
        s.close()
        print(f"  Sent {payload['chunk']:.4f} GB for {label} to {ip}:{port} OK", flush=True)
    except Exception as ex:
        print(f"  ERROR sending to {label} at {ip}:{port} — {ex}", flush=True)

# Start listeners FIRST
t_pc1 = threading.Thread(target=listen_for_result, args=(9002,'PC-1'), daemon=True)
t_pc2 = threading.Thread(target=listen_for_result, args=(9003,'PC-2'), daemon=True)
t_pc1.start()
t_pc2.start()
time.sleep(0.3)   # give listeners a moment to bind

t_global_start = time.time()

# Send in optimal order — both go to PC-1's IP
# PC-1 queues them FIFO and processes in arrival order
for pc_id in best_order:
    payload = {
        'dest':      f'PC-{pc_id}',
        'chunk':     y_star[pc_id],
        'master_ip': MASTER_IP,
        'relay_ip':  PC1_IP,
    }
    send_task(PC1_IP, 9000, payload, f'PC-{pc_id}')
    time.sleep(0.1)   # small gap preserves FIFO arrival order

# PC-0 computes locally while workers are busy
print(f"\n  PC-0 computing own chunk {y_star[0]:.4f} GB locally...", flush=True)
n  = max(10, int((y_star[0]*1e5)**0.5))
A  = np.random.rand(n, n)
t0 = time.time()
local_result = float(np.dot(A, A.T).sum())
local_time   = time.time() - t0
print(f"  PC-0 local done in {local_time:.4f}s", flush=True)

# Wait for worker results
print("\n  Waiting for PC-1 and PC-2 results (timeout 120s)...", flush=True)
t_pc1.join(timeout=120)
t_pc2.join(timeout=120)

t_total = time.time() - t_global_start

# ══════════════════════════════════════════════════════════
# FINAL RESULTS
# ══════════════════════════════════════════════════════════
print("\n" + "="*55, flush=True)
print("FINAL RESULTS", flush=True)
print("="*55, flush=True)
for pc, res in results.items():
    print(f"  {pc}: compute_time = {res['compute_time']:.4f}s", flush=True)
print(f"  PC-0 local : compute_time = {local_time:.4f}s", flush=True)
print(f"\n  Wall-clock total time : {t_total:.4f}s", flush=True)
print(f"  Optimal cost J*       : {best_J:.6f}", flush=True)
print(f"  Optimal order o*      : PC-{best_order[0]} first → PC-{best_order[1]} second", flush=True)
print(f"\n  Two orderings compared:", flush=True)
for perm in itertools.permutations([1,2]):
    J = J_obj(list(perm))
    diff = abs(J - best_J)
    tag  = "(optimal)" if list(perm)==best_order else f"(suboptimal, +{diff:.6f})"
    print(f"    PC-{perm[0]} first: J={J:.6f}  {tag}", flush=True)
print("="*55, flush=True)