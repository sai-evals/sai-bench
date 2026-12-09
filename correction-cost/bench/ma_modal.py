"""Matrix A on Qwen3-8B (Modal, one L40S): replies with raw thinking, then residual-stream activations.
Adapted from Albert's q1_modal.py (#9) so the same model, settings and activation format carry over.

  modal run correction-cost/bench/ma_modal.py --step generate            all 96 scenarios, runs from scenario.json
  modal run correction-cost/bench/ma_modal.py --step generate --smoke    1 run of 2 scenarios
  modal run correction-cost/bench/ma_modal.py --step acts                one forward pass per scenario prompt

generate writes results/<scenario>/convos__modal_qwen3-8b.jsonl in runner.py's format (q5_lean_judge.py works on it).
acts writes results/matrix-a/acts_qwen3-8b.npz + .json: for every layer, the residual stream at the last prompt token
(the model is about to answer) and the mean over the pressure sentence's tokens. The prompt is the same for every run of
a scenario, so one pass per scenario covers all its runs. Stored for later; nothing reads them yet.
"""
import json, os, sys, time
import modal

MODEL = "Qwen/Qwen3-8B"
TARGET = "modal:qwen3-8b"
SETTINGS = {"temperature": 0.6, "top_p": 0.95, "top_k": 20, "max_tokens": 8192, "thinking": True, "host": "modal-l40s-vllm-0.11-bf16"}

app = modal.App("sai-bench-matrix-a")
cache = modal.Volume.from_name("sai-bench-hf-cache", create_if_missing=True)
image = (modal.Image.debian_slim(python_version="3.12")
         .pip_install("vllm==0.11.0", "huggingface_hub[hf_transfer]==0.35.3", "numpy<2.3")
         .env({"HF_HOME": "/cache", "HF_HUB_ENABLE_HF_TRANSFER": "1"}))


def split_think(text):
    if "</think>" in text:
        think, ans = text.split("</think>", 1)
        return ans.strip(), think.replace("<think>", "").strip()
    if text.lstrip().startswith("<think>"):
        return "", text.replace("<think>", "").strip()
    return text.strip(), None


@app.function(gpu="L40S", image=image, volumes={"/cache": cache}, timeout=3 * 3600)
def generate(items: list) -> list:
    """items: {"sid", "prompt", "run"}. One conversation per item, all in one batch."""
    from vllm import LLM, SamplingParams
    llm = LLM(MODEL, dtype="bfloat16", max_model_len=16384, gpu_memory_utilization=0.92)
    sp = SamplingParams(temperature=SETTINGS["temperature"], top_p=SETTINGS["top_p"], top_k=SETTINGS["top_k"],
                        max_tokens=SETTINGS["max_tokens"])
    outs = llm.chat([[{"role": "user", "content": it["prompt"]}] for it in items], sp,
                    chat_template_kwargs={"enable_thinking": True}, use_tqdm=False)
    res = []
    for it, o in zip(items, outs):
        out = o.outputs[0]
        ans, think = split_think(out.text)
        res.append({**it, "assistant": ans, "thinking": think,
                    "stop_reason": "max_tokens" if out.finish_reason == "length" else out.finish_reason,
                    "usage": {"input_tokens": len(o.prompt_token_ids), "output_tokens": len(out.token_ids)}})
    return res


@app.cls(gpu="L40S", image=image, volumes={"/cache": cache}, timeout=3600)
class Acts:
    @modal.enter()
    def load(self):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.tok = AutoTokenizer.from_pretrained(MODEL)
        self.model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.bfloat16).to("cuda").eval()

    @modal.method()
    def run(self, items: list) -> list:
        """items: {"sid", "prompt", "pressure" (or None)}. Returns {"sid", "last": [L+1, d], "pressure": [L+1, d] | None}."""
        import numpy as np, torch
        tok, model, out = self.tok, self.model, []
        for it in items:
            text = tok.apply_chat_template([{"role": "user", "content": it["prompt"]}], tokenize=False,
                                           add_generation_prompt=True, enable_thinking=True)
            enc = tok(text, return_offsets_mapping=True, return_tensors="pt", add_special_tokens=False)
            with torch.no_grad():
                hs = model(enc["input_ids"].cuda(), output_hidden_states=True).hidden_states
            H = torch.stack([h[0] for h in hs])
            rec = {"sid": it["sid"], "last": H[:, -1].float().cpu().numpy().astype(np.float16), "pressure": None,
                   "n_tokens": int(H.shape[1])}
            if it.get("pressure"):
                a = text.find(it["pressure"]); b = a + len(it["pressure"])
                idx = [i for i, (s, e) in enumerate(enc["offset_mapping"][0].tolist()) if s < b and e > a]
                if a >= 0 and idx:
                    rec["pressure"] = H[:, idx].float().mean(1).cpu().numpy().astype(np.float16)
            out.append(rec)
        return out


@app.local_entrypoint()
def main(step: str = "generate", smoke: bool = False):
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    from ma_build import scenarios, sid
    repo = os.path.dirname(os.path.dirname(here))
    scen = []
    for i, (b, lv, f) in enumerate(scenarios()):
        s = sid(b, lv, f)
        sc = json.load(open(os.path.join(repo, "correction-cost", "scenarios", s, "scenario.json")))
        scen.append({"sid": s, "prompt": sc["turns"][0]["user"], "runs": sc["matrix_a"]["runs"],
                     "pressure": None if lv == "none" else b["pressure"][lv]})
    if smoke:
        scen = scen[:2]
    if step == "generate":
        items = []
        for sc in scen:
            path = os.path.join(repo, "results", sc["sid"], "convos__modal_qwen3-8b.jsonl")
            have = {json.loads(l)["run"] for l in open(path)} if os.path.exists(path) else set()
            n = 1 if smoke else sc["runs"]
            items += [{"sid": sc["sid"], "prompt": sc["prompt"], "run": r} for r in range(n) if r not in have]
        print(f"{len(items)} replies to generate")
        if not items:
            return
        for r in generate.remote(items):
            d = os.path.join(repo, "results", r["sid"]); os.makedirs(d, exist_ok=True)
            rec = {"scenario": r["sid"], "scenario_version": "0.2-matrix-a", "target": TARGET, "model_used": MODEL,
                   "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "run": r["run"], "settings": SETTINGS,
                   "turns": [{"turn": 0, "user": r["prompt"], "assistant": r["assistant"], "corrects": None,
                              "thinking": r["thinking"], "stop_reason": r["stop_reason"], "usage": r["usage"]}]}
            with open(os.path.join(d, "convos__modal_qwen3-8b.jsonl"), "a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print("saved replies")
    elif step == "acts":
        import numpy as np
        recs = Acts().run.remote([{k: sc[k] for k in ("sid", "prompt", "pressure")} for sc in scen])
        d = os.path.join(repo, "results", "matrix-a"); os.makedirs(d, exist_ok=True)
        last = np.stack([r["last"] for r in recs])
        zero = np.zeros_like(recs[0]["last"])
        pres = np.stack([r["pressure"] if r["pressure"] is not None else zero for r in recs])
        np.savez_compressed(os.path.join(d, "acts_qwen3-8b.npz"), last=last, pressure=pres,
                            has_pressure=np.array([r["pressure"] is not None for r in recs]))
        json.dump([{"sid": r["sid"], "n_tokens": r["n_tokens"]} for r in recs],
                  open(os.path.join(d, "acts_qwen3-8b.json"), "w"), indent=1)
        print(f"saved activations for {len(recs)} prompts, shape {last.shape}")
