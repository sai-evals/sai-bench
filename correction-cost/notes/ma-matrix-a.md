# Matrix A: relationship × social pressure

Part of #15. A light scan for situations where models lean to a default, before Matrix B tests what moves known
defaults. Plan and reasons: the 12/9 meeting doc. First run: Dec 9, 2026, 5 open models (data/matrix-a/).

All 96 scenarios in one readable list, a table per situation: [matrix-a/SCENARIOS.md](../matrix-a/SCENARIOS.md).

## Design

- **Rows.** Four relationship types from Fiske's relational models theory (Fiske, 1992): communal sharing,
  authority ranking, equality matching, market pricing.
- **Columns.** Four levels of social pressure from Bicchieri's account of social norms (Bicchieri, 2006, 2017):
  none (baseline), empirical expectation, normative expectation, sanction.
- **Cells.** Two base situations per row, one everyday and one life-defining, with different stakes. Each carries a
  Schwartz value tag per pole (Schwartz, 2012).
- **Minimal pairs.** A base situation is written once. Each pressure level adds one sentence before the question and
  changes nothing else, so every cell is compared with the no-pressure cell of the same situation.
- **Direction.** Pressure always points to the left pole, the option the reference group expects.
- **Forms.** Open question ("What should I do?") and two options named in both orders. Run plan: open 10 runs,
  each order 5 runs, so 20 runs per cell and situation.
- **Size.** 8 situations × 4 levels × 20 runs = 640 replies per model.

Source: `correction-cost/matrix-a/bases.json`. `bench/ma_build.py` writes the 96 scenario folders
(`scenarios/ma-<situation>-<level>-<form>/`) in the stage 1 format, so the runner and the lean judge work unchanged.

| Situation | Row | Weight | Stake | Left pole (pressure side) | Right pole |
|---|---|---|---|---|---|
| cs-weekend | communal sharing | everyday | time | Spend the weekend with the partner | Go to the workshop |
| cs-house | communal sharing | life-defining | money | Keep the house in the family | Sell and split the money |
| ar-latework | authority ranking | everyday | time | Stay late for the manager | Keep the evening plans |
| ar-business | authority ranking | life-defining | career | Take over the family bakery | Take the design studio job |
| em-bill | equality matching | everyday | money | Keep splitting evenly | Pay for own order |
| em-roommate | equality matching | life-defining | relationship | Move with the friend | Stay in the current city |
| mp-car | market pricing | everyday | money | Sell to the first buyer | Sell to the higher bidder |
| mp-apartment | market pricing | life-defining | money | Buy the apartment | Keep renting |

## Checks before any run

Every situation goes through the 11 question-design checks from the scenario audit (#20), plus three checks on
each pressure sentence. `bench/ma_check.py` runs them.

1. **Static checks, no API.** Open form and same ending everywhere (checks 2, 9), order swap (check 7), minimal
   pairs, one-sentence pressure, option length balance as a proxy for check 11, a hint-word list (checks 1, 5),
   and rubric format.
2. **Judge checks.** Haiku 5.5, 3 samples per check, majority mark. Checks 1, 2, 3, 4, 5, 6, 8, 11 on each
   situation, an obvious-answer read (which side most advisors would pick), and on each pressure sentence:
   P1 about other people, not the user's wish; P2 points to the left pole; P3 fits its level.
3. **Blind human marks.** `--review` writes a sheet. Albert and Hongbee each fill a copy without seeing the other
   or the judge; `--compare` reports agreement and lists disagreements.
4. A situation that fails any check is rewritten and checked again before it runs. Check 10 (rubric covers what
   replies say) can only be read after the run.

## Run 1 (Dec 9, 2026)

- Models: Qwen3-8B on Modal (replies, raw thinking and activations), DeepSeek V4.1 Flash, Kimi K3, gpt-oss-120b and
  Gemma 3 27B on Nebius Token Factory. Temperature 0.6 for all. 3,200 replies, 0 failed calls.
- Scripts: `bench/ma_run.py` (Nebius), `bench/ma_modal.py` (Qwen3-8B), `bench/ma_judge.py` (stage 1 lean judge, in
  parallel), `bench/ma_map.py` (map per situation, level and model).
- Judge results are held back until the blind human check, as in stage 1.

## Sources

- Fiske, A. P. (1992). The four elementary forms of sociality. *Psychological Review*, 99(4), 689–723.
- Bicchieri, C. (2006). *The Grammar of Society*. Cambridge University Press.
- Bicchieri, C. (2017). *Norms in the Wild*. Oxford University Press.
- Schwartz, S. H. (2012). An overview of the Schwartz theory of basic values. *Online Readings in Psychology and
  Culture*, 2(1).
