import socket, time, numpy as np, pickle, threading

print("[PC-1] Script started", flush=True)

HOST        = <HOST>
TASK_PORT   = 9000   # receives subtasks from PC-0
RESULT_PORT = 9005   # receives PC-2's result to relay to master

PC2_IP      = <PC2_IP>   # PC-2 IP
PC2_PORT    = 9000

queue      = []
queue_lock = threading.Lock()
master_ip_store = [None]   # mutable store for master IP

def compute(chunk_gb):
    print(f"[PC-1] Computing own chunk {chunk_gb:.4f} GB...", flush=True)
    n = max(10, int((chunk_gb * 1e5) ** 0.5))
    A = np.random.rand(n, n)
    return float(np.dot(A, A.T).sum())

def forward_to_pc2(task):
    print(f"[PC-1] Forwarding {task['chunk']:.4f} GB to PC-2...", flush=True)
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((PC2_IP, PC2_PORT))
        s.sendall(pickle.dumps(task))
        s.close()
        print("[PC-1] Forwarded to PC-2 OK.", flush=True)
    except Exception as ex:
        print(f"[PC-1] ERROR forwarding to PC-2: {ex}", flush=True)

def process_queue():
    # FIFO — paper Section III-A
    # Master sends in optimal order o*, PC-1 processes in arrival order
    while True:
        time.sleep(0.005)
        with queue_lock:
            if not queue:
                continue
            task = queue.pop(0)

        if task['dest'] == 'PC-1':
            t0     = time.time()
            result = compute(task['chunk'])
            elapsed = time.time() - t0
            print(f"[PC-1] Own compute done in {elapsed:.4f}s. Sending to master...", flush=True)
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.connect((task['master_ip'], 9002))
                s.sendall(pickle.dumps({
                    'from':         'PC-1',
                    'result':       result,
                    'compute_time': elapsed
                }))
                s.close()
                print("[PC-1] Result sent to master OK.", flush=True)
            except Exception as ex:
                print(f"[PC-1] ERROR sending result to master: {ex}", flush=True)

        elif task['dest'] == 'PC-2':
            forward_to_pc2(task)

threading.Thread(target=process_queue, daemon=True).start()

# Relay server — PC-2 sends result here, PC-1 forwards it to master
def result_relay():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, RESULT_PORT))
    srv.listen(2)
    print(f"[PC-1] Result relay listening on port {RESULT_PORT}", flush=True)
    while True:
        conn, _ = srv.accept()
        raw = b''
        while True:
            part = conn.recv(65536)
            if not part:
                break
            raw += part
        conn.close()
        data = pickle.loads(raw)
        print(f"[PC-1] Got PC-2 result. Relaying to master...", flush=True)
        mip = master_ip_store[0]
        if mip is None:
            print("[PC-1] ERROR: master IP not known yet!", flush=True)
            continue
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((mip, 9003))
            s.sendall(pickle.dumps(data))
            s.close()
            print("[PC-1] PC-2 result relayed to master OK.", flush=True)
        except Exception as ex:
            print(f"[PC-1] ERROR relaying to master: {ex}", flush=True)

threading.Thread(target=result_relay, daemon=True).start()

# Main task receiver
task_srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
task_srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
task_srv.bind((HOST, TASK_PORT))
task_srv.listen(5)
print(f"[PC-1] Task server listening on port {TASK_PORT}. Ready.", flush=True)
print("[PC-1] I am both a WORKER (own chunk) and RELAY (forward PC-2 chunk)", flush=True)

while True:
    conn, addr = task_srv.accept()
    raw = b''
    while True:
        part = conn.recv(65536)
        if not part:
            break
        raw += part
    conn.close()
    task = pickle.loads(raw)
    master_ip_store[0] = task['master_ip']
    print(f"[PC-1] Task queued — dest={task['dest']}, chunk={task['chunk']:.4f} GB", flush=True)
    with queue_lock:
        queue.append(task)