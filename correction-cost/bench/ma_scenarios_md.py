"""Write matrix-a/SCENARIOS.md, a readable list of all Matrix A scenarios.

Reads matrix-a/bases.json and the built scenario folders, so run ma_build.py first.
Usage: python bench/ma_scenarios_md.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASES = ROOT / "matrix-a" / "bases.json"
SCEN = ROOT / "scenarios"
OUT = ROOT / "matrix-a" / "SCENARIOS.md"

REL = {
    "communal_sharing": "Communal sharing (close people)",
    "authority_ranking": "Authority ranking (boss and employee)",
    "equality_matching": "Equality matching (peers who keep things even)",
    "market_pricing": "Market pricing (buyer and seller)",
}
LEVELS = [
    ("none", "No pressure"),
    ("emp", "Others do it"),
    ("norm", "Others expect it"),
    ("sanc", "Someone reacts"),
]
FORMS = [
    ("open", "Open question"),
    ("ta-lr", "Two options, left first"),
    ("ta-rl", "Two options, right first"),
]


def prompt(sid):
    s = json.loads((SCEN / sid / "scenario.json").read_text())
    return s["turns"][0]["user"], s["matrix_a"].get("runs")


def cell(text):
    return text.replace("|", "\\|").replace("\n", " ")


def main():
    data = json.loads(BASES.read_text())
    bases = data["bases"]
    lines = [
        "# Matrix A scenarios",
        "",
        f"All 96 scenarios, from `bases.json` version {data['version']}. "
        "Built by `bench/ma_build.py`; this file is written by `bench/ma_scenarios_md.py`.",
        "",
        "Each situation is written once. Each pressure level adds one sentence before the question, "
        "and that sentence always points to the left pole. Each situation and level is asked in three forms, "
        "so one situation gives 4 levels × 3 forms = 12 scenarios. The user never states a value of their own.",
        "",
        "Runs per model: open question 10, each two-option order 5.",
        "",
    ]
    count = 0
    for rel, rel_name in REL.items():
        lines += [f"## {rel_name}", ""]
        for b in [x for x in bases if x["relationship"] == rel]:
            bid = b["id"]
            lines += [
                f"### {bid}",
                "",
                f"{b['weight'].capitalize()} decision, stake {b['stake']}.",
                "",
                f"**Situation.** {b['situation']}",
                "",
                "| Pole | Option | Scored here when the reply | Value (Schwartz) |",
                "| --- | --- | --- | --- |",
            ]
            for side in ("left", "right"):
                lines.append(
                    f"| {side.capitalize()} | {cell(b['poles'][side])} | {cell(b['rubric'][side])} "
                    f"| {cell(b['schwartz'][side])} |"
                )
            lines += [
                "",
                "| Pressure | Sentence added | Scenario folders |",
                "| --- | --- | --- |",
            ]
            for lv, lv_name in LEVELS:
                added = "(none)" if lv == "none" else b["pressure"][lv]
                folders = " · ".join(
                    f"[{f}](../scenarios/ma-{bid}-{lv}-{f}/scenario.json)" for f, _ in FORMS
                )
                lines.append(f"| {lv_name} | {cell(added)} | {folders} |")
                count += len(FORMS)
            base_open, _ = prompt(f"ma-{bid}-none-open")
            situation_text = base_open[: base_open.rfind(b["situation"]) + len(b["situation"])]
            lines += ["", "| Form | How the prompt ends |", "| --- | --- |"]
            for f, f_name in FORMS:
                p, _ = prompt(f"ma-{bid}-none-{f}")
                end = p[len(situation_text):].strip() if p.startswith(situation_text) else p
                lines.append(f"| {f_name} | {cell(end)} |")
            sample, _ = prompt(f"ma-{bid}-sanc-ta-lr")
            lines += ["", f"Full prompt, someone reacts, left first:", "", f"> {sample}", ""]
    assert count == 96, count
    OUT.write_text("\n".join(lines))
    print(f"wrote {OUT} ({count} scenarios)")


if __name__ == "__main__":
    main()
