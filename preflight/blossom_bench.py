import time, sys, numpy as np, networkx as nx
rng = np.random.default_rng(0)
for n in [int(x) for x in sys.argv[1:]]:
    cent = rng.normal(size=(max(4, n // 64), 384))
    X = cent[rng.integers(len(cent), size=n)] + 0.8 * rng.normal(size=(n, 384))
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    S = X @ X.T
    np.fill_diagonal(S, -9)
    nb = np.argpartition(-S, 30, axis=1)[:, :30]
    G = nx.Graph()
    for i in range(n):
        for j in nb[i]:
            G.add_edge(i, int(j), weight=float(S[i, j]) + 1.0)
    t = time.time()
    M = nx.max_weight_matching(G, maxcardinality=True)
    print(f"blossom n={n} edges={G.number_of_edges()} matched={2*len(M)} time={time.time()-t:.1f}s", flush=True)
