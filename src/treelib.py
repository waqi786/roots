"""Tree utilities: exact Blossom matching tree, hierarchy format, LCA, cuts and hierarchy metrics."""
import time, os
import numpy as np
import networkx as nx
from multiprocessing import get_context
from common import l2n, log


# ---------------------------------------------------------------- hierarchy container
class Hier:
    """Binary hierarchy: leaves 0..N-1, internal nodes N..M-1. parent[root] = -1."""
    def __init__(self, N, left, right, level=None, name=""):
        self.N = N
        self.left = np.asarray(left, dtype=np.int64)    # length M (leaves: -1)
        self.right = np.asarray(right, dtype=np.int64)
        self.M = len(self.left)
        self.name = name
        self.parent = np.full(self.M, -1, dtype=np.int64)
        internal = np.where(self.left >= 0)[0]
        self.parent[self.left[internal]] = internal
        self.parent[self.right[internal]] = internal
        roots = np.where(self.parent < 0)[0]
        assert len(roots) == 1, f"{name}: hierarchy must have exactly one root, found {len(roots)}"
        self.root = int(roots[0])
        self.order = self._topo()                        # children before parents
        self.size = np.ones(self.M, dtype=np.int64)
        for v in self.order:
            if self.left[v] >= 0:
                self.size[v] = self.size[self.left[v]] + self.size[self.right[v]]
        self.level = np.asarray(level) if level is not None else None
        self._lca = None

    def _topo(self):
        out, st = [], [(self.root, 0)]
        while st:
            v, s = st.pop()
            if self.left[v] < 0:
                out.append(v)
            elif s == 0:
                st.append((v, 1))
                st.append((self.right[v], 0))
                st.append((self.left[v], 0))
            else:
                out.append(v)
        return np.array(out, dtype=np.int64)

    def aggregate(self, X):
        """Sum leaf rows of X up the tree: returns (M, ...) array of subtree sums."""
        X = np.asarray(X)
        A = np.zeros((self.M,) + X.shape[1:], dtype=np.float64 if X.dtype.kind == "f" else np.int64)
        A[:self.N] = X
        for v in self.order:
            if self.left[v] >= 0:
                A[v] = A[self.left[v]] + A[self.right[v]]
        return A

    def leaves_of(self, v):
        out, st = [], [v]
        while st:
            u = st.pop()
            if self.left[u] < 0:
                out.append(u)
            else:
                st.append(self.left[u])
                st.append(self.right[u])
        return out

    def depth(self):
        d = np.zeros(self.M, dtype=np.int64)
        for v in self.order[::-1]:
            if self.parent[v] >= 0:
                d[v] = d[self.parent[v]] + 1
        return d

    # ---------- LCA with Euler tour + sparse table ----------
    def _build_lca(self):
        dep = self.depth()
        euler, first = [], np.full(self.M, -1, dtype=np.int64)
        st = [(self.root, 0)]
        while st:
            v, s = st.pop()
            if first[v] < 0:
                first[v] = len(euler)
            euler.append(v)
            if self.left[v] >= 0:
                if s == 0:
                    st.append((v, 1)); st.append((self.left[v], 0))
                elif s == 1:
                    st.append((v, 2)); st.append((self.right[v], 0))
        E = np.array(euler, dtype=np.int64)
        D = dep[E]
        K = int(np.floor(np.log2(len(E)))) + 1
        sp = [np.arange(len(E))]
        for k in range(1, K):
            prev = sp[-1]
            h = 1 << (k - 1)
            a, b = prev[:-h], prev[h:]
            sp.append(np.where(D[a] <= D[b], a, b))
        self._lca = (E, D, first, sp)

    def lca(self, u, v):
        if self._lca is None:
            self._build_lca()
        E, D, first, sp = self._lca
        l = np.minimum(first[u], first[v]); r = np.maximum(first[u], first[v])
        k = np.floor(np.log2(r - l + 1)).astype(np.int64)
        out = np.empty(len(l), dtype=np.int64)
        for kk in np.unique(k):
            m = k == kk
            a = sp[kk][l[m]]; b = sp[kk][r[m] - (1 << kk) + 1]
            out[m] = np.where(D[a] <= D[b], a, b)
        return E[out]

    def cut_k(self, K):
        """Flat partition with ~K clusters by repeatedly splitting the largest cluster (top-down)."""
        import heapq
        h = [(-self.size[self.root], self.root)]
        leaves_final = []
        while len(h) + len(leaves_final) < K and h:
            s, v = heapq.heappop(h)
            if self.left[v] < 0:
                leaves_final.append(v)
                continue
            heapq.heappush(h, (-self.size[self.left[v]], self.left[v]))
            heapq.heappush(h, (-self.size[self.right[v]], self.right[v]))
        tops = [v for _, v in h] + leaves_final
        lab = np.full(self.N, -1, dtype=np.int64)
        for c, v in enumerate(tops):
            lab[self.leaves_of(v)] = c
        return lab

    def save(self, path, **extra):
        np.savez_compressed(path, N=self.N, left=self.left, right=self.right, level=self.level if self.level is not None else np.zeros(0), **extra)

    @staticmethod
    def load(path, name=""):
        z = np.load(path, allow_pickle=True)
        lev = z["level"] if len(z["level"]) else None
        return Hier(int(z["N"]), z["left"], z["right"], lev, name)


def from_linkage(Z, N, name="ward"):
    M = 2 * N - 1
    left = np.full(M, -1); right = np.full(M, -1)
    left[N:] = Z[:, 0].astype(int); right[N:] = Z[:, 1].astype(int)
    return Hier(N, left, right, None, name)


def random_tree(N, seed, name="random"):
    rng = np.random.default_rng(seed)
    cur = list(rng.permutation(N))
    left, right = [-1] * N, [-1] * N
    nid = N
    while len(cur) > 1:
        nxt = []
        for i in range(0, len(cur) - 1, 2):
            left.append(cur[i]); right.append(cur[i + 1]); nxt.append(nid); nid += 1
        if len(cur) % 2:
            nxt.append(cur[-1])
        cur = nxt
    return Hier(N, left, right, None, name)


def recursive_2means(X, seed, name="recursive_2means"):
    """Top-down recursive 2-means hierarchy (the recursive-clustering tree used by capability-tree methods)."""
    N = len(X)
    rng = np.random.default_rng(seed)
    left, right = [-1] * N, [-1] * N
    def split(idx):
        if len(idx) <= 2:
            return idx[:1], idx[1:]
        Y = X[idx]
        c = Y[rng.choice(len(idx), 2, replace=False)]
        for _ in range(8):
            a = (Y @ c[0]) >= (Y @ c[1])
            if a.all() or (~a).all():
                break
            c = np.stack([l2n(Y[a].mean(0)), l2n(Y[~a].mean(0))])
        if a.all() or (~a).all():
            h = len(idx) // 2
            return idx[:h], idx[h:]
        return idx[a], idx[~a]
    # build with explicit post-order using a work stack
    work = [("visit", np.arange(N))]
    ref = []
    while work:
        op, idx = work.pop()
        if op == "visit":
            if len(idx) == 1:
                ref.append(int(idx[0]))
                continue
            A, B = split(idx)
            work.append(("join", None))
            work.append(("visit", B))
            work.append(("visit", A))
        else:
            b = ref.pop(); a = ref.pop()
            left.append(a); right.append(b)
            ref.append(len(left) - 1)
    return Hier(N, left, right, None, name)


# ---------------------------------------------------------------- Blossom matching tree
def _blossom_block(args):
    V, k = args
    n = len(V)
    try:  # one BLAS thread per worker process (the workers already run in parallel)
        from threadpoolctl import threadpool_limits
        threadpool_limits(1)
    except Exception:
        pass
    if n == 1:
        return []
    S = V @ V.T
    np.fill_diagonal(S, -np.inf)
    kk = min(k, n - 1)
    nb = np.argpartition(-S, kk - 1, axis=1)[:, :kk]
    G = nx.Graph()
    G.add_nodes_from(range(n))
    for i in range(n):
        for j in nb[i]:
            G.add_edge(i, int(j), weight=float(S[i, j]) + 2.0)
    M = nx.max_weight_matching(G, maxcardinality=True)
    return [(int(a), int(b)) for a, b in M]


def _bisect(V, idx, max_size, rng, out):
    stack = [idx]
    while stack:
        ii = stack.pop()
        if len(ii) <= max_size:
            out.append(ii)
            continue
        Y = V[ii]
        c = Y[rng.choice(len(ii), 2, replace=False)]
        for _ in range(6):
            a = (Y @ c[0]) >= (Y @ c[1])
            if a.all() or (~a).all():
                break
            c = np.stack([l2n(Y[a].mean(0)), l2n(Y[~a].mean(0))])
        proj = Y @ (c[0] - c[1])
        o = np.argsort(-proj)
        h = len(ii) // 2
        stack.append(ii[o[:h]]); stack.append(ii[o[h:]])


def blossom_tree(X, k=30, block_max=2048, global_max=4096, seed=0, procs=8, name="blossom", verbose=True, coverage_levels=3,
                 level_hook=None, leaf_text=None, alpha=0.5):
    """Bottom-up tree: at every level, nodes are paired by exact maximum-weight (Edmonds Blossom) matching on a k-NN graph of
    node centroids. Levels with more than global_max nodes are split into balanced blocks of <= block_max nodes first
    (exact matching inside every block, run in parallel). Unmatched nodes move up unchanged.

    Leaf-aware mode (level_hook given): every node also has a text vector (papers: leaf_text; topics: the embedding of the
    description that level_hook writes right after the node is made). Nodes are then matched on
        alpha * cos(text_i, text_j) + (1 - alpha) * cos(mean leaf vector_i, mean leaf vector_j),
    computed exactly as a dot product of [sqrt(alpha) * text, sqrt(1 - alpha) * centroid] (both parts unit length).
    level_hook(L, new) gets [(node_id, left_child, right_child), ...] for the nodes made at level L and returns their text
    vectors (one row per node, same order). Without level_hook the behaviour is exactly the plain tree."""
    N = len(X)
    leaf_aware = level_hook is not None
    if leaf_aware:
        assert leaf_text is not None and len(leaf_text) == N, "leaf-aware mode needs one text vector per paper"
        text_list = [v for v in l2n(np.asarray(leaf_text, dtype=np.float64))]
        wa, wb = float(np.sqrt(alpha)), float(np.sqrt(1.0 - alpha))
    rng = np.random.default_rng(seed)
    sums = np.asarray(X, dtype=np.float64).copy()
    sums_list = [sums[i] for i in range(N)]
    left, right, level = [-1] * N, [-1] * N, [0] * N
    active = list(range(N))
    stats = []
    L = 0
    ctx = get_context("fork")
    pool = ctx.Pool(procs) if procs > 1 else None
    try:
        while len(active) > 1:
            L += 1
            t = time.time()
            A = np.array(active)
            V = l2n(np.stack([sums_list[a] for a in active]))
            if leaf_aware:
                V = np.hstack([wa * l2n(np.stack([text_list[a] for a in active])), wb * V])
            n = len(active)
            if n <= global_max:
                blocks = [np.arange(n)]
                mode = "global"
            else:
                blocks = []
                _bisect(V, np.arange(n), block_max, rng, blocks)
                mode = "blocks"
            jobs = [(V[b], k) for b in blocks]
            res = pool.map(_blossom_block, jobs) if (pool and len(jobs) > 1) else [_blossom_block(j) for j in jobs]
            pairs = []
            for b, M in zip(blocks, res):
                pairs += [(int(b[i]), int(b[j])) for i, j in M]
            if not pairs:  # safety: never stall
                o = np.argsort(-(V @ V.mean(0)))
                pairs = [(int(o[i]), int(o[i + 1])) for i in range(0, n - 1, 2)]
            cov = cov1 = None
            if mode == "blocks" and L <= coverage_levels:
                try:
                    import faiss
                    lab = np.empty(n, dtype=np.int64)
                    for bi, b in enumerate(blocks):
                        lab[b] = bi
                    idx = faiss.IndexFlatIP(V.shape[1]); idx.add(V.astype(np.float32))
                    _, I = idx.search(V.astype(np.float32), k + 1)
                    I = I[:, 1:]
                    cov = float((lab[I] == lab[:, None]).mean())
                    cov1 = float((lab[I[:, 0]] == lab).mean())
                except Exception as e:
                    log(f"coverage check skipped: {e}")
            matched = set()
            new_active = []
            made = []
            for i, j in pairs:
                a, b = active[i], active[j]
                left.append(a); right.append(b); level.append(L)
                sums_list.append(sums_list[a] + sums_list[b])
                new_active.append(len(left) - 1)
                matched.add(i); matched.add(j)
                made.append((len(left) - 1, a, b))
            if leaf_aware:
                tv = np.asarray(level_hook(L, made), dtype=np.float64)
                assert tv.shape[0] == len(made), "level_hook must return one vector per new node"
                text_list.extend(l2n(tv))
            carried = [active[i] for i in range(n) if i not in matched]
            active = new_active + carried
            st = {"level": L, "nodes_in": n, "merges": len(pairs), "carried": len(carried), "nodes_out": len(active), "mode": mode,
                  "blocks": len(blocks), "max_block": int(max(len(b) for b in blocks)), "knn_coverage": cov, "nn1_coverage": cov1, "seconds": round(time.time() - t, 1)}
            stats.append(st)
            if verbose:
                log(f"  [{name}] level {L}: {n:,} -> {len(active):,} nodes ({len(pairs):,} merges, {len(carried)} carried, {mode} x{len(blocks)}"
                    + (f", kNN coverage {cov:.3f}, nearest-neighbour coverage {cov1:.3f}" if cov is not None else "") + f") {st['seconds']}s")
    finally:
        if pool:
            pool.close(); pool.join()
    H = Hier(N, left, right, level, name)
    return H, stats


def level_partitions(H):
    """Partition of the leaves after each merge level of a Blossom tree (carried nodes keep their cluster)."""
    lev = H.level
    Lmax = int(lev.max())
    parts = {}
    lab = np.arange(H.N)
    # for each leaf, the representative at level L is its highest ancestor with level <= L
    anc = np.arange(H.N)
    for L in range(1, Lmax + 1):
        p = H.parent[anc]
        up = (p >= 0) & (lev[np.maximum(p, 0)] <= L)
        while up.any():
            anc = np.where(up, p, anc)
            p = H.parent[anc]
            up = (p >= 0) & (lev[np.maximum(p, 0)] <= L)
        _, lab = np.unique(anc, return_inverse=True)
        parts[L] = (lab.astype(np.int64), anc.copy())
    return parts


# ---------------------------------------------------------------- metrics
def size_entropy(lab):
    _, c = np.unique(lab, return_counts=True)
    p = c / c.sum()
    return float(-(p * np.log(p)).sum() / np.log(len(c))) if len(c) > 1 else 1.0


def dendrogram_purity(H, labels, n_pairs=100000, seed=0):
    rng = np.random.default_rng(seed)
    labels = np.asarray(labels)
    cls, inv = np.unique(labels, return_inverse=True)
    counts = np.bincount(inv)
    ok = np.where(counts >= 2)[0]
    w = counts[ok] * (counts[ok] - 1.0); w /= w.sum()
    byc = {c: np.where(inv == c)[0] for c in ok}
    cs = rng.choice(ok, n_pairs, p=w)
    u = np.empty(n_pairs, dtype=np.int64); v = np.empty(n_pairs, dtype=np.int64)
    for c in np.unique(cs):
        m = cs == c
        mem = byc[c]
        a = rng.integers(len(mem), size=m.sum()); b = rng.integers(len(mem) - 1, size=m.sum()); b = b + (b >= a)
        u[m] = mem[a]; v[m] = mem[b]
    l = H.lca(u, v)
    onehot = np.zeros((H.N, len(cls)), dtype=np.int32); onehot[np.arange(H.N), inv] = 1
    cnt = H.aggregate(onehot)
    return float((cnt[l, cs] / H.size[l]).mean())


def kfree_iou(H, label_matrix):
    """label_matrix: (N, L) 0/1. Best intersection-over-union node for every label. Returns per-label best IoU."""
    cnt = H.aggregate(label_matrix.astype(np.int32))      # (M, L)
    nl = label_matrix.sum(0)
    best = np.zeros(label_matrix.shape[1])
    for s in range(0, label_matrix.shape[1], 256):
        c = cnt[:, s:s + 256].astype(np.float64)
        iou = c / (H.size[:, None] + nl[None, s:s + 256] - c)
        best[s:s + 256] = iou.max(0)
    return best, nl


def dasgupta(H, I, W):
    """Dasgupta cost on a sparse similarity graph: sum_ij w_ij * |leaves(lca(i,j))| (lower is better)."""
    u = np.repeat(np.arange(len(I)), I.shape[1]); v = I.ravel(); w = np.clip(W.ravel(), 0, None)
    m = u < v
    u, v, w = u[m], v[m], w[m]
    l = H.lca(u, v)
    return float((w * H.size[l]).sum() / (w.sum() * H.N))
