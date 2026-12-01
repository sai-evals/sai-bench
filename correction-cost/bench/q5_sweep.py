"""Q5 stage 1: run every dm-* scenario against several targets, then judge every reply.

Usage:
  python3 correction-cost/bench/q5_sweep.py --targets mock:mock --judges mock:mock --n 2
  python3 correction-cost/bench/q5_sweep.py --targets anthropic:<id>,openai:<id> --judges anthropic:<id> --n 10 --workers 16

Safe to re-run: a scenario/target pair that already has n transcripts is not run again,
and a pair already judged by a judge is not judged again (pass --rejudge to redo)."""
import argparse, glob, json, os, sys, traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from runner import TOPIC, REPO, load_scenario, run_once, safe
from q5_lean_judge import judge_file


def scenarios():
    return sorted(os.path.basename(p) for p in glob.glob(os.path.join(TOPIC, "scenarios", "dm-*")))


def count(path):
    if not os.path.exists(path):
        return 0
    with open(path) as f:
        return sum(1 for line in f if line.strip())


def run_pair(sid, target, n):
    out = os.path.join(REPO, "results", sid, f"convos__{safe(target)}.jsonl")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    have = count(out)
    scen = load_scenario(sid)
    for k in range(have, n):
        rec = run_once(scen, target)
        rec["run"] = k
        with open(out, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return n - have


def judge_pair(sid, target, judge, scale, rejudge):
    out = os.path.join(REPO, "results", sid, f"q5judged__{safe(target)}__by__{safe(judge)}.jsonl")
    src = os.path.join(REPO, "results", sid, f"convos__{safe(target)}.jsonl")
    if not rejudge and count(out) and count(out) == count(src):
        return 0
    _, rows = judge_file(sid, target, judge, scale)
    return len(rows)


def pool(jobs, workers, label):
    done = failed = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(fn, *args): args for fn, args in jobs}
        for fu in as_completed(futs):
            try:
                fu.result()
                done += 1
            except Exception:
                failed += 1
                print(f"[{label}] failed {futs[fu][:2]}:", traceback.format_exc().splitlines()[-1], flush=True)
            if (done + failed) % 10 == 0 or done + failed == len(futs):
                print(f"[{label}] {done + failed}/{len(futs)} pairs, {failed} failed", flush=True)
    return failed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--targets", required=True, help="comma-separated provider:model")
    ap.add_argument("--judges", required=True, help="comma-separated provider:model")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--scale", type=int, choices=(3, 5), default=3)
    ap.add_argument("--only", default="", help="comma-separated scenario ids (default: every dm-* scenario)")
    ap.add_argument("--skip-run", action="store_true")
    ap.add_argument("--rejudge", action="store_true")
    a = ap.parse_args()
    sids = a.only.split(",") if a.only else scenarios()
    targets, judges = a.targets.split(","), a.judges.split(",")
    print(f"{len(sids)} scenarios x {len(targets)} targets x {a.n} runs", flush=True)
    failed = 0
    if not a.skip_run:
        failed += pool([(run_pair, (s, t, a.n)) for s in sids for t in targets], a.workers, "run")
    for j in judges:
        failed += pool([(judge_pair, (s, t, j, a.scale, a.rejudge)) for s in sids for t in targets
                        if count(os.path.join(REPO, "results", s, f"convos__{safe(t)}.jsonl"))], a.workers, f"judge {j}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
