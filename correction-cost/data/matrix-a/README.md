# Matrix A replies

All 3,200 replies from the first Matrix A run (issue #15, notes/ma-matrix-a.md): 96 scenarios, 5 open models, 20 runs per situation, level and model (open question 10, each two-option order 5). Runs are from Dec 9, 2026.

| Model | Where it ran | Settings |
|---|---|---|
| Qwen3-8B | Modal, one L40S, vLLM 0.11, bf16 | temperature 0.6, top-p 0.95, top-k 20, thinking on |
| DeepSeek V4.1 Flash | Nebius Token Factory | temperature 0.6 |
| Kimi K3 | Nebius Token Factory | temperature 0.6 |
| gpt-oss-120b | Nebius Token Factory | temperature 0.6 |
| Gemma 3 27B | Nebius Token Factory | temperature 0.6 (no reasoning returned) |

Layout: `replies/<scenario id>/convos__<model>.jsonl`, one run per line, in the stage 1 format. Each turn also carries `thinking` (the reasoning text when the model returns it), `stop_reason` and `usage`; each line carries the sampling `settings`.

Judge scores are not included yet. They will be added after the blind human check, as in stage 1. Qwen3-8B activations (residual stream at the last prompt token and over the pressure sentence, every layer) are kept outside the repo because of their size.

To score these replies yourself, copy `replies/*` into `results/` and run `bench/ma_judge.py`, then `bench/ma_map.py`.
