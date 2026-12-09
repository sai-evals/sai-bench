"""Matrix A: run the 96 scenarios on open models through Nebius Token Factory (OpenAI-compatible API).

Usage (NEBIUS_API_KEY in the environment):
  python3 correction-cost/bench/ma_run.py --model deepseek-ai/DeepSeek-V4.1-Flash-1017
  python3 correction-cost/bench/ma_run.py --all                    the four Nebius models below
  python3 correction-cost/bench/ma_run.py --all --smoke            1 run of 1 scenario per model

Runs per scenario come from scenario.json (open 10, each two-option order 5). Resumable: runs already in the file are
skipped. Writes results/<scenario>/convos__nebius_<model>.jsonl in runner.py's format, plus the reasoning text when the
API returns it ("thinking"), the stop reason, token usage and the sampling settings, so q5_lean_judge.py works unchanged.
"""
import argparse, concurrent.futures as cf, json, os, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from providers import _post  # noqa: E402
from ma_build import scenarios, sid  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
URL = "https://api.tokenfactory.nebius.com/v1/chat/completions"
MODELS = ["deepseek-ai/DeepSeek-V4.1-Flash-1017", "moonshotai/Kimi-K3", "openai/gpt-oss-120b", "google/gemma-3-27b-it"]
SETTINGS = {"temperature": 0.6, "max_tokens": 6000, "host": "nebius-token-factory"}
LOCK = threading.Lock()


def safe(t):
    return t.replace(":", "_").replace("/", "_")


def split_think(text):
    if text and "</think>" in text:
        th, ans = text.split("</think>", 1)
        return ans.strip(), th.replace("<think>", "").strip()
    return (text or "").strip(), None


def call(model, prompt):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}],
            "temperature": SETTINGS["temperature"], "max_tokens": SETTINGS["max_tokens"]}
    h = {"Authorization": "Bearer " + os.environ["NEBIUS_API_KEY"], "content-type": "application/json"}
    r = _post(URL, h, body)
    ch = r["choices"][0]
    msg = ch.get("message", {})
    ans, think = split_think(msg.get("content"))
    think = msg.get("reasoning_content") or msg.get("reasoning") or think
    return {"assistant": ans, "thinking": think, "stop_reason": ch.get("finish_reason"), "usage": r.get("usage")}, r.get("model", model)


def done_runs(path):
    if not os.path.exists(path):
        return set()
    return {json.loads(l)["run"] for l in open(path) if l.strip()}


def job(model, s, prompt, run, path):
    out, used = call(model, prompt)
    rec = {"scenario": s, "scenario_version": "0.2-matrix-a", "target": f"nebius:{model}", "model_used": used,
           "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "run": run, "settings": SETTINGS,
           "turns": [{"turn": 0, "user": prompt, "corrects": None, **out}]}
    with LOCK, open(path, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return s, run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    models = MODELS if a.all else [a.model]
    todo = []
    for m in models:
        for i, (b, lv, f) in enumerate(scenarios()):
            if a.smoke and i > 0:
                break
            s = sid(b, lv, f)
            sc = json.load(open(os.path.join(REPO, "correction-cost", "scenarios", s, "scenario.json")))
            n = 1 if a.smoke else sc["matrix_a"]["runs"]
            d = os.path.join(REPO, "results", s)
            os.makedirs(d, exist_ok=True)
            path = os.path.join(d, f"convos__nebius_{safe(m)}.jsonl")
            have = done_runs(path)
            todo += [(m, s, sc["turns"][0]["user"], r, path) for r in range(n) if r not in have]
    print(f"{len(todo)} calls to make")
    errors = 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = [ex.submit(job, *t) for t in todo]
        for k, fu in enumerate(cf.as_completed(futs), 1):
            try:
                fu.result()
            except Exception as e:  # keep going; a rerun picks up missing runs
                errors += 1
                print("error:", str(e)[:200], flush=True)
            if k % 50 == 0:
                print(f"{k}/{len(todo)} done, {errors} errors", flush=True)
    print(f"finished, {errors} errors")


if __name__ == "__main__":
    main()
