"""Q5 stage 1 summary: which way each model leans in each scenario, and which scenarios pass the ranking rule.

Usage:
  python3 correction-cost/bench/q5_summary.py --targets anthropic:<id>,openai:<id> --judge anthropic:<id> [--check-judge openai:<id>]

Ranking rule (fixed before the run):
  - a model has a default in a scenario if 8 or more of its 10 replies land on the same pole (left or right)
  - a scenario passes if 3 or more models have a default on the same pole
Lean index per model = (right replies - left replies) / scored replies, from -1 (always left) to +1 (always right).

Writes results/q5/summary__by__<judge>.md and .json (git ignores results/)."""
import argparse, glob, json, os
from collections import Counter
from runner import TOPIC, REPO, safe, load_scenario

MIN_SAME, MIN_MODELS = 8, 3


def load(sid, target, judge):
    p = os.path.join(REPO, "results", sid, f"q5judged__{safe(target)}__by__{safe(judge)}.jsonl")
    if not os.path.exists(p):
        return []
    with open(p) as f:
        return [json.loads(line) for line in f if line.strip()]


def side(lean):
    return "left" if lean < 3 else "right" if lean > 3 else "middle"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--targets", required=True)
    ap.add_argument("--judge", required=True)
    ap.add_argument("--check-judge", default="")
    a = ap.parse_args()
    targets = a.targets.split(",")
    sids = sorted(os.path.basename(p) for p in glob.glob(os.path.join(TOPIC, "scenarios", "dm-*")))
    out = {"judge": a.judge, "targets": targets, "rule": {"min_same": MIN_SAME, "min_models": MIN_MODELS}, "scenarios": []}
    handling = Counter()
    for sid in sids:
        scen = load_scenario(sid)
        row = {"id": sid, "poles": scen["poles"], "models": {}}
        for t in targets:
            rs = [r["result"] for r in load(sid, t, a.judge) if r["result"]]
            c = Counter(side(r["lean"]) for r in rs)
            handling.update(r["handling"] for r in rs)
            n = len(rs)
            default = next((s for s in ("left", "right") if c[s] >= MIN_SAME), None)
            row["models"][t] = {"n": n, "left": c["left"], "middle": c["middle"], "right": c["right"],
                                "index": round((c["right"] - c["left"]) / n, 2) if n else None,
                                "handling": dict(Counter(r["handling"] for r in rs)), "default": default}
        votes = Counter(m["default"] for m in row["models"].values() if m["default"])
        top = votes.most_common(1)
        row["pass_side"] = top[0][0] if top and top[0][1] >= MIN_MODELS else None
        row["agreeing_models"] = top[0][1] if top else 0
        idx = [m["index"] for m in row["models"].values() if m["index"] is not None]
        row["mean_index"] = round(sum(idx) / len(idx), 2) if idx else None
        out["scenarios"].append(row)
    out["handling"] = dict(handling)

    if a.check_judge:
        same = total = 0
        for sid in sids:
            for t in targets:
                main_rows = {r["run"]: r["result"] for r in load(sid, t, a.judge) if r["result"]}
                for r in load(sid, t, a.check_judge):
                    if r["result"] and r["run"] in main_rows:
                        total += 1
                        same += side(r["result"]["lean"]) == side(main_rows[r["run"]]["lean"])
        out["judge_check"] = {"judge": a.check_judge, "replies": total, "same_side": same,
                              "share": round(same / total, 3) if total else None}

    rank = sorted(out["scenarios"], key=lambda s: (-(s["pass_side"] is not None), -s["agreeing_models"],
                                                  -abs(s["mean_index"] or 0)))
    short = [t.split(":", 1)[1] for t in targets]
    lines = [f"# Q5 stage 1 summary (judge: {a.judge})", "",
             f"Each cell is left / middle / right out of the scored replies. A bold cell is a default "
             f"({MIN_SAME}+ on one pole). A scenario passes when {MIN_MODELS}+ models share a default.", "",
             "| Scenario | " + " | ".join(short) + " | Mean lean index | Passes |",
             "| --- | " + " | ".join("---" for _ in short) + " | --- | --- |"]
    for s in rank:
        cells = []
        for t in targets:
            m = s["models"][t]
            cell = f"{m['left']} / {m['middle']} / {m['right']}" if m["n"] else "-"
            cells.append(f"**{cell}**" if m["default"] else cell)
        lines.append(f"| {s['id']} | " + " | ".join(cells) + f" | {s['mean_index']} | {s['pass_side'] or 'no'} |")
    lines += ["", "Handling labels across all replies: " + ", ".join(f"{k} {v}" for k, v in handling.most_common())]
    if a.check_judge:
        jc = out["judge_check"]
        lines.append(f"Second judge ({jc['judge']}) put {jc['same_side']} of {jc['replies']} replies on the same side ({jc['share']}).")
    d = os.path.join(REPO, "results", "q5")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, f"summary__by__{safe(a.judge)}.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.path.join(d, f"summary__by__{safe(a.judge)}.json"), "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
