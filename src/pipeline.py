"""CANOPY: runs every stage of the ICLR 2027 atlas in order, inside one Slurm job.

* finished stages are marked in state/ and skipped after a resubmission
* every LLM call is cached on disk the moment it finishes, so an interrupted stage resumes without repeating work
* SIGUSR1 / SIGTERM (sent by Slurm 15 minutes before the time limit) -> stop cleanly, exit code 99 -> the wrapper resubmits
* a stage that fails twice is recorded and the pipeline continues with every stage that does not depend on it
"""
import os, sys, time, json, importlib, traceback, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PROJ, D_STATE, log, jdump, jload, install_signal_handlers, STOP, StopRequested
from llm import SM

STAGES = [
    ("s01_prepare", [], None),
    ("s02_embed", ["s01_prepare"], None),
    ("s03_tree", ["s02_embed"], None),
    ("s04_describe", ["s03_tree"], ["judge_a", "writer_2", "writer_3"]),
    ("s05_evaluate", ["s04_describe"], ["judge_a", "judge_b"]),
    ("s06_taxonomy", ["s01_prepare"], "self"),
    ("s07_ladder", ["s05_evaluate"], "self"),
    ("s08_extras", ["s04_describe", "s06_taxonomy"], ["judge_a", "writer_2", "writer_3"]),
    ("s09_analysis", ["s03_tree"], None),
    ("s10_figures", ["s09_analysis"], None),
    ("s11_viewer", ["s04_describe"], None),
    ("s12_report", ["s09_analysis"], None),
    ("s13_atlas", ["s09_analysis"], None),
    ("s14_fixes", ["s05_evaluate", "s08_extras"], "self"),
    ("s15_insights", ["s09_analysis", "s06_taxonomy"], None),
    ("s16_export", ["s12_report"], None),
]
STATUS = os.path.join(D_STATE, "stage_status.json")


CURRENT = {"stage": None}


def heartbeat():
    """Every 15 minutes: write a checkpoint record (current stage, LLM calls saved so far)."""
    import threading
    def run():
        while True:
            time.sleep(900)
            try:
                cache = os.path.join(D_STATE, "llm_cache")
                n = {f[:-6]: sum(1 for _ in open(os.path.join(cache, f))) for f in os.listdir(cache) if f.endswith(".jsonl")}
                jdump({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "stage": CURRENT["stage"], "llm_calls_saved": n,
                       "job": os.environ.get("SLURM_JOB_ID")}, os.path.join(D_STATE, "heartbeat.json"))
                log(f"15-minute checkpoint: stage {CURRENT['stage']}, LLM calls saved {sum(n.values()):,}")
            except Exception:
                pass
    threading.Thread(target=run, daemon=True).start()


def main():
    install_signal_handlers()
    heartbeat()
    force = len(sys.argv) > 1 and sys.argv[1] == "--force"   # --force s14 s09 ...: re-run these stages in this order
    only = sys.argv[2:] if force else sys.argv[1:]  # optional: run selected stages only
    st = jload(STATUS, {})
    log(f"pipeline start in {PROJ}; status so far: " + (", ".join(f"{k}={v['state']}" for k, v in st.items()) or "fresh run"))
    code = 0
    try:
        plan = [next(x for x in STAGES if x[0] == n) for n in only] if force else STAGES
        for name, deps, servers in plan:
            if only and name not in only:
                continue
            s = st.get(name, {})
            tag = os.environ.get("CANOPY_RUN_TAG", "")
            if s.get("state") == "done" and (not force or (tag and s.get("run") == tag)):
                log(f"== {name}: already done, skipped")
                continue
            bad = [d for d in deps if st.get(d, {}).get("state") != "done"]
            if bad:
                log(f"== {name}: skipped because it needs {bad}")
                st[name] = {**s, "state": "blocked", "needs": bad}
                jdump(st, STATUS)
                continue
            for attempt in range(2):
                if STOP["flag"]:
                    raise StopRequested()
                t = time.time()
                CURRENT["stage"] = name
                log(f"== {name}: start (attempt {attempt + 1})")
                st[name] = {**st.get(name, {}), "state": "running", "started": time.strftime("%Y-%m-%d %H:%M:%S")}
                jdump(st, STATUS)
                try:
                    if servers is None:
                        SM.stop_all()
                    elif servers != "self":
                        SM.ensure(servers)
                    mod = importlib.import_module(name)
                    mod.main()
                    st[name] = {"state": "done", "run": os.environ.get("CANOPY_RUN_TAG", ""), "minutes": round((time.time() - t) / 60, 1), "finished": time.strftime("%Y-%m-%d %H:%M:%S")}
                    jdump(st, STATUS)
                    log(f"== {name}: done in {(time.time() - t) / 60:.1f} min")
                    break
                except StopRequested:
                    st[name] = {**st[name], "state": "interrupted"}
                    jdump(st, STATUS)
                    raise
                except Exception as e:
                    tb = traceback.format_exc()
                    log(f"!! {name} failed (attempt {attempt + 1}): {e}\n{tb}")
                    st[name] = {**st[name], "state": "failed", "error": str(e)[:500], "trace": tb[-2500:],
                                "fails": st.get(name, {}).get("fails", 0) + 1}
                    jdump(st, STATUS)
                    if STOP["flag"]:
                        raise StopRequested()
        failed = [k for k, v in st.items() if v.get("state") != "done"]
        code = 0 if not failed else 1
        log("pipeline finished; " + ("all stages done" if not failed else f"not done: {failed}"))
    except StopRequested:
        log("stopped on request: everything finished so far is saved")
        code = 99
    finally:
        SM.stop_all()
    sys.exit(code)


if __name__ == "__main__":
    main()
