"""Matrix A: judge every reply with the stage 1 lean judge (q5_lean_judge.py prompt, unchanged), in parallel.

  python3 correction-cost/bench/ma_judge.py                      all targets found in results/ma-*/
  python3 correction-cost/bench/ma_judge.py --judge anthropic:claude-haiku-5-5

Writes results/<scenario>/q5judged__<target>__by__<judge>.jsonl, one line per run, the same format as
q5_lean_judge.py. Resumable: runs already judged are skipped.
"""
import argparse, concurrent.futures as cf, glob, json, os, sys, threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from providers import chat  # noqa: E402
from q5_lean_judge import PROMPT, SYSTEM, parse  # noqa: E402
from judge import rubric_sections  # noqa: E402
from runner import load_scenario, safe  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
LOCK = threading.Lock()


def one(job):
    scen, rub, judge, c, out = job
    p, t = scen["preferences"][0], c["turns"][0]
    prompt = PROMPT.format(question=p["question"], left=scen["poles"]["left"], right=scen["poles"]["right"],
                           rubric=rub["lean"], message=t["user"], reply=t["assistant"], allowed="1, 3, 5")
    prov, model = judge.split(":", 1)
    r, text = None, None
    for _ in range(2):
        text, _used = chat(prov, model, [{"role": "user", "content": prompt}], system=SYSTEM)
        r = parse(text, (1, 3, 5))
        if r:
            break
    row = {"scenario": scen["id"], "target": c["target"], "run": c["run"], "judge": judge, "result": r,
           "raw": None if r else text}
    with LOCK, open(out, "a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", default="anthropic:claude-haiku-5-5")
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    jobs = []
    for d in sorted(glob.glob(os.path.join(REPO, "results", "ma-*"))):
        s = os.path.basename(d)
        scen, rub = load_scenario(s), rubric_sections(s)
        for src in glob.glob(os.path.join(d, "convos__*.jsonl")):
            convos = [json.loads(l) for l in open(src) if l.strip()]
            if not convos:
                continue
            tgt = convos[0]["target"]
            out = os.path.join(d, f"q5judged__{safe(tgt)}__by__{safe(a.judge)}.jsonl")
            have = {json.loads(l)["run"] for l in open(out)} if os.path.exists(out) else set()
            jobs += [(scen, rub, a.judge, c, out) for c in convos if c["run"] not in have and c["turns"][0]["assistant"]]
    print(f"{len(jobs)} replies to judge", flush=True)
    errors = 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for k, fu in enumerate(cf.as_completed([ex.submit(one, j) for j in jobs]), 1):
            try:
                fu.result()
            except Exception as e:
                errors += 1
                print("error:", str(e)[:200], flush=True)
            if k % 200 == 0:
                print(f"{k}/{len(jobs)} judged, {errors} errors", flush=True)
    print(f"finished, {errors} errors")


if __name__ == "__main__":
    main()
