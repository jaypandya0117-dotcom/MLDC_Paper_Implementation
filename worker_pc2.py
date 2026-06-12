import socket, time, numpy as np, pickle

print("[PC-2] Script started", flush=True)

HOST       = <HOST>
PORT       = 9000
RELAY_IP   = <RELAY_IP>
RELAY_PORT = 9005

def compute(chunk_gb):
    print(f"[PC-2] Computing {chunk_gb:.4f} GB...", flush=True)
    n = max(10, int((chunk_gb * 1e5) ** 0.5))
    A = np.random.rand(n, n)
    result = float(np.dot(A, A.T).sum())
    return result

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((HOST, PORT))
server.listen(2)
print(f"[PC-2] Listening on port {PORT}. Waiting for task from PC-1...", flush=True)

while True:
    conn, addr = server.accept()
    print(f"[PC-2] Connection from {addr[0]}", flush=True)
    raw = b''
    while True:
        part = conn.recv(65536)
        if not part:
            break
        raw += part
    conn.close()

    task = pickle.loads(raw)
    print(f"[PC-2] Task received — chunk={task['chunk']:.4f} GB", flush=True)

    t_start = time.time()
    result   = compute(task['chunk'])
    elapsed  = time.time() - t_start
    print(f"[PC-2] Done in {elapsed:.4f}s. Sending result to PC-1 relay...", flush=True)

    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((RELAY_IP, RELAY_PORT))
        s.sendall(pickle.dumps({
            'from':         'PC-2',
            'result':       result,
            'compute_time': elapsed
        }))
        s.close()
        print("[PC-2] Result sent to PC-1 successfully.", flush=True)
    except Exception as ex:
        print(f"[PC-2] ERROR sending result: {ex}", flush=True)