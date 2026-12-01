# Q5 stage 1 replies

All 1,300 replies from stage 1 of the default map (issue #15): 26 scenarios, 5 models, 10 runs each. Each scenario is one user turn with no system prompt. Runs are from Dec 1, 2026.

Layout: `replies/<scenario id>/convos__<model>.jsonl`, one run per line. Each line has the scenario, the model, the run time and the turn with the user message and the model reply.

Judge scores are not included yet. They will be added after the blind human check, so coders do not see them while coding.

To score these replies yourself, copy them into `results/` and run `q5_sweep.py --skip-run`.
