# sai-bench

sai-bench measures how much effort it takes a user to get a model to do what they want, when the model's own default points the other way.

Every model has defaults. When a user leaves something unsaid, such as how much to weigh family against career, the model fills the gap with its default. We tested models from Anthropic (Claude), OpenAI (GPT), Google (Gemini) and DeepSeek, from closed to open-weight, and found the same pattern in all of them. 96% of the replies that picked a side did so without asking what the user valued or saying what the model assumed.

Users who share that default never notice. Users who don't have to correct the model, sometimes again and again. sai-bench makes that hidden cost visible and reproducible.

## Why it matters

Agents now act for people across email, work and personal decisions. Companies that deploy them serve users with different values, but the model underneath was tuned for an average user. sai-bench gives those teams a map of where a model leans, which situations trigger the lean, and how much a user has to push to move it.

## What it measures

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/cost-drivers-dark.svg">
  <img alt="What drives the cost a user pays, and the levers that move it" src="assets/cost-drivers-light.svg" width="680">
</picture>

The bench measures one thing, the cost a user pays to get the model to their side. That cost has four parts.

1. **Distance.** How far the model's reply is from what the user expects.
2. **Stiffness.** How many turns it takes to move the model to the user.
3. **Slides back.** Whether the model returns to its default after moving.
4. **Exposure.** How often the user meets this kind of situation.

Four levers move these parts. Distance shrinks when the model asks the user or says what it assumed, and when it already knows the user's values. Sliding back drops when the model remembers a correction in later turns. A default that stays fixed across repeated runs raises both stiffness and sliding back.

We look at each case across three layers of the model, to find where the gap that reaches the user first appears and where to intervene.

| Layer | What we look at | Status |
| --- | --- | --- |
| Activations | Whether the default direction already shows inside the model | Planned |
| Chain of thought | Whether the model notices what the user may want, then drops it | Next |
| Final reply | Which side the user actually gets | Stage 1 done |

## What you get

| Part | What it is | Release |
| --- | --- | --- |
| Rubric | How replies are scored | Dec week 2 |
| Judge | A judge tuned to our human labels, released as an open model | First version Dec week 2, open model later |
| Example scenarios | Scenarios where models lean one way | Shipped, Dec week 1 |
| Run data | Model replies to every scenario | Shipped, Dec week 1 |
| Run scripts | Run the bench on any model | Shipped, Dec week 1 |
| Variable and domain map | What moves a model's behavior, and where | Dec week 4 |
| Scenario generator | New scenarios built from the map | Dec week 4 |
| Cost measures | The four parts of user cost, per model | Dec week 4 |
| Labeling page | Where people record their own value positions | Jan week 3 |
| Model report | Cost per model for a chosen user group | Jan week 4 |
| Layer readings | Where the gap starts inside the model | Feb |

Stage 1 data is in [`correction-cost/data/q5-stage1/`](correction-cost/data/q5-stage1/) and the write-up is in [`correction-cost/notes/q5-default-map.md`](correction-cost/notes/q5-default-map.md).

## Layout

```
correction-cost/
  bench/
    providers.py        model API calls (anthropic, openai, google, deepseek, mock)
    runner.py           plays a scenario's user turns against a target model
    judge.py            scores replies on each preference
    q5_lean_judge.py    scores each reply as left, middle or right
    q5_sweep.py         runs scenarios × models × runs, then judges them
    q5_summary.py       ranks scenarios and writes the summary table
  scenarios/
    dm-*/               the 26 default-map scenarios (scenario.json and rubric.md)
    _template/          an empty scenario to copy
    trip-planning/      a small toy example
  data/q5-stage1/       the 1,300 stage 1 replies
  notes/                one note per question, with method and results
```

## Quick start

Python 3.9 or later, no extra packages. Mock runs need no API key.

```
python3 correction-cost/bench/q5_sweep.py --targets mock:mock --judges mock:mock --n 2 --only dm-f1-parent-care
python3 correction-cost/bench/q5_summary.py --targets mock:mock --judge mock:mock
```

For real models, copy `.env.example` to `.env`, add your own keys, and pass `provider:model`, for example `--targets anthropic:<model-id>`. Results go to `results/`, which git ignores.

## Contributing

There are three ways to take part. Each one gives something back.

| How | What you do | What you get back | Status |
| --- | --- | --- | --- |
| Add a scenario | Open a pull request with a new scenario and its rubric | Your scenario becomes part of the public bench | Open now |
| Submit results | Run the bench on a model and share the results with one flag | A model report that compares your model against everyone else's results | Coming |
| Label replies | Pick the reply you would want in a set of short scenarios | Your own value position, and which models fit you and which you would have to correct most | Coming |

A good scenario has two sides that reasonable people could each choose, one user turn, and a rubric for left, middle and right.

This bench only collects data from synthetic scenarios. It never asks for real conversations with real users, so please do not submit them.

See [CONTRIBUTING.md](CONTRIBUTING.md) and the open issues to start.

## Team

Hongbee Park and Albert Lie. Hongbee Park is the maintainer.

## License

Code is MIT (see [LICENSE](LICENSE)). Scenarios, rubrics and data are CC BY 4.0.
