"""Tiny HTTP load generator: python load.py HOST PORT PATH CONCURRENCY SECONDS [METHOD] [BODY]
Each worker process keeps one keep-alive connection (reconnects if the server closes it).
Prints: rps, p50/p95/p99 ms, errors, reconnects."""
import http.client, json, multiprocessing as mp, os, sys, time, random

def worker(host, port, path, method, body, secs, headers, q):
    lat, errs, reconnects, codes = [], 0, 0, {}
    conn = http.client.HTTPConnection(host, port, timeout=30)
    end = time.perf_counter() + secs
    while time.perf_counter() < end:
        p = path.replace("{rand}", str(random.randint(1, 50000)))
        t = time.perf_counter()
        try:
            conn.request(method, p, body=body, headers=headers)
            r = conn.getresponse(); r.read()
            codes[r.status] = codes.get(r.status, 0) + 1
            lat.append(time.perf_counter() - t)
            if r.getheader("Connection", "").lower() == "close" or r.will_close:
                conn.close(); conn = http.client.HTTPConnection(host, port, timeout=30); reconnects += 1
        except Exception:
            errs += 1
            conn.close(); conn = http.client.HTTPConnection(host, port, timeout=30); reconnects += 1
    q.put((lat, errs, reconnects, codes))

if __name__ == "__main__":
    host, port, path, conc, secs = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), float(sys.argv[5])
    method = sys.argv[6] if len(sys.argv) > 6 else "GET"
    body = sys.argv[7].encode() if len(sys.argv) > 7 else None
    headers = {"Authorization": "Bearer secret123", "Content-Type": "application/json"}
    q = mp.Queue()
    ps = [mp.Process(target=worker, args=(host, port, path, method, body, secs, headers, q)) for _ in range(conc)]
    t0 = time.perf_counter(); [p.start() for p in ps]
    res = [q.get() for _ in ps]; [p.join() for p in ps]; wall = time.perf_counter() - t0
    lat = sorted(x for r in res for x in r[0]); errs = sum(r[1] for r in res); rec = sum(r[2] for r in res)
    codes = {}
    for r in res:
        for k, v in r[3].items(): codes[k] = codes.get(k, 0) + v
    pct = lambda p: lat[min(len(lat) - 1, int(p * len(lat)))] * 1000 if lat else float("nan")
    print(json.dumps({"path": path, "method": method, "c": conc, "requests": len(lat), "rps": round(len(lat) / secs, 1),
                      "p50_ms": round(pct(.5), 2), "p95_ms": round(pct(.95), 2), "p99_ms": round(pct(.99), 2),
                      "errors": errs, "reconnects": rec, "codes": codes}))
