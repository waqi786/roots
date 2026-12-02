"""Shared helpers: paths, config, logging, JSON, stage status, plotting style."""
import os, sys, json, time, re, hashlib, traceback, signal
import numpy as np

PROJ = os.environ.get("PROJ", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CFG = json.load(open(os.path.join(PROJ, "configs", "config.json")))
CFG.update(json.loads(os.environ.get("CFG_OVERRIDE", "{}")))
SEED = CFG["seed"]

D_RAW = os.path.join(PROJ, "data", "raw")
D_PROC = os.path.join(PROJ, "data", "processed")
D_STATE = os.path.join(PROJ, "state")
D_CACHE = os.path.join(D_STATE, "llm_cache")
OUT = os.path.join(PROJ, "outputs")
O = {k: os.path.join(OUT, k) for k in
     ["tree", "llm", "eval", "taxonomy", "calibration", "radar", "forecast", "figures", "viewer", "report", "tables", "human_eval",
      "baselines", "analysis"]}
for d in [D_PROC, D_STATE, D_CACHE] + list(O.values()):
    os.makedirs(d, exist_ok=True)

FAKE_EMB = bool(os.environ.get("FAKE_EMB"))
FAKE_VLLM = bool(os.environ.get("FAKE_VLLM"))

STOP = {"flag": False}


class StopRequested(Exception):
    pass


def _on_signal(sig, frame):
    if not STOP["flag"]:
        log(f"signal {sig} received: finishing in-flight work, saving and stopping")
    STOP["flag"] = True


def install_signal_handlers():
    for s in (signal.SIGTERM, signal.SIGUSR1, signal.SIGINT):
        try:
            signal.signal(s, _on_signal)
        except Exception:
            pass


def check_stop():
    if STOP["flag"]:
        raise StopRequested()


T0 = time.time()


def log(*a):
    msg = " ".join(str(x) for x in a)
    print(f"[{time.strftime('%m-%d %H:%M:%S')} +{(time.time() - T0) / 60:6.1f}m] {msg}", flush=True)


def jdump(obj, path, indent=1):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=indent, default=_jdefault)
    os.replace(tmp, path)


def _jdefault(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return str(o)


def jload(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path) as f:
        return json.load(f)


def rnd(x, k=4):
    try:
        x = float(x)
        return None if not np.isfinite(x) else round(x, k)
    except Exception:
        return None


def sha1(s):
    return hashlib.sha1(s.encode("utf-8")).hexdigest()


def l2n(x):
    x = np.asarray(x, dtype=np.float32)
    return x / np.clip(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12, None)


def clip_words(t, n):
    w = str(t if t is not None else "").split()
    return " ".join(w) if len(w) <= n else " ".join(w[:n]) + " ..."


def clean_ws(t):
    return re.sub(r"\s+", " ", str(t if t is not None else "")).strip()


# ---------------- results registry (headline numbers for the report) ----------------
RES_PATH = os.path.join(O["analysis"], "results.json")


def res_update(section, d):
    r = jload(RES_PATH, {})
    r.setdefault(section, {}).update(d)
    jdump(r, RES_PATH)


def res_get():
    return jload(RES_PATH, {})


# ---------------- safe sub-analysis runner ----------------
ERR_PATH = os.path.join(O["analysis"], "errors.json")


def safe(name):
    """Decorator: run a sub-analysis, log and record any error, never crash the whole stage."""
    def deco(fn):
        def wrap(*a, **k):
            t = time.time()
            log(f"--- {name}")
            try:
                out = fn(*a, **k)
                log(f"--- {name} done ({time.time() - t:.0f}s)")
                return out
            except StopRequested:
                raise
            except Exception as e:
                tb = traceback.format_exc()
                log(f"!!! {name} FAILED: {e}\n{tb}")
                errs = jload(ERR_PATH, {})
                errs[name] = {"error": str(e), "trace": tb[-3000:], "time": time.strftime("%Y-%m-%d %H:%M:%S")}
                jdump(errs, ERR_PATH)
                return None
        return wrap
    return deco


# ---------------- figure style ----------------
COL = {"red": "#D62728", "green": "#2CA02C", "blue": "#1F77B4", "orange": "#FF7F0E", "purple": "#9467BD", "brown": "#8C564B",
       "black": "#000000"}
PALETTE = [COL["blue"], COL["red"], COL["green"], COL["orange"], COL["purple"], COL["brown"]]
DPI = int(os.environ.get("FIG_DPI", 900))


def mpl_setup():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.size": 10, "axes.titlesize": 11.5, "axes.titleweight": "bold", "axes.labelsize": 10.5, "axes.labelweight": "bold",
        "axes.linewidth": 1.4, "axes.edgecolor": "black", "xtick.major.width": 1.2, "ytick.major.width": 1.2,
        "legend.frameon": True, "legend.edgecolor": "black", "legend.framealpha": 1.0, "legend.fontsize": 8.5,
        "axes.prop_cycle": matplotlib.cycler(color=PALETTE), "figure.dpi": 100, "savefig.bbox": "tight", "savefig.pad_inches": 0.12,
        "axes.labelpad": 7, "xtick.major.pad": 4, "ytick.major.pad": 4, "axes.titlepad": 9,
    })
    return plt


def pad_axis(ax, which="both", frac=0.08):
    """Extend axes a little beyond the data so points never sit on the edge."""
    if which in ("both", "y"):
        lo, hi = ax.get_ylim()
        r = (hi - lo) or 1.0
        ax.set_ylim(lo - frac * r, hi + frac * r)
    if which in ("both", "x"):
        lo, hi = ax.get_xlim()
        r = (hi - lo) or 1.0
        ax.set_xlim(lo - frac * r, hi + frac * r)


def savefig(fig, name):
    p = os.path.join(O["figures"], name)
    fig.savefig(p + ".png", dpi=DPI)
    fig.savefig(p + ".pdf")
    import matplotlib.pyplot as plt
    plt.close(fig)
    return p + ".png"
