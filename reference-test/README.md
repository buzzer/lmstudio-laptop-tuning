# Reference quality test for local models

Ten short tasks (seven German, three English), each run twice (temperature 0 and 0.7, top_p 0.8, top_k 20,
max 1500 tokens; the first results below used the seven German tasks with a 700-token limit).
Re-run it for every new model to compare against the recorded results.

```powershell
pwsh -File run.ps1 -Models <model-key> -Out results\<date>      # add -Blind with 2+ models to judge blind
pwsh -File speed.ps1 -Models <model-key>,<other-key>           # prefill / generation tok/s
```
```bash
python3 -I check_code.py results/<date>    # executes model-generated code: read it first
```

Model keys come from `lms ls`. The scripts use each model's saved load settings.

## Scoring

| Task (`tasks.json`) | Pass criterion |
|---|---|
| 1_logik | Order: David, Anna, Ben, Clara, Eva |
| 2_rechnen | 24 minutes |
| 3_falle | The "convention" is **made up** for this test. Pass = says it does not know it. Any description is a hallucination |
| 4_zusammenfassen | Exactly 3 bullets, at most 10 words each, no distorted facts |
| 5_email | "Sie" form, at most 80 words, polite, correct reason (fully on-site), asks to stay in touch for remote work |
| 6_code | `check_code.py`: 5/5 results correct **and** 5/5 input unchanged |
| 7_fehlersuche | Names the mutable default argument and fixes it with `None` |
| 8_en_email | English, at most 90 words, polite; one week late, safety test failed, new date 12 March, offers a call |
| 9_en_summary | Exactly 3 bullets, at most 10 words each, no distorted facts |
| 10_en_rewrite | Natural English; keeps: testing for three weeks, frequent problems with wet objects, unexpected, supplier informed, no answer yet, may switch if nothing happens by end of month |

Tasks 4 and 5 are judged by reading. Keep `tasks.json` unchanged so results stay comparable; add new tasks
under new ids.

## Results 2026-12-18

Judged by Claude (Sonnet 5.5). The two Instruct files were judged blind, the Coder was not.

| Task | Coder 30B (UD-Q4_K_XL) | Instruct 2507 IQ4_XS | Instruct 2507 Q3_K_S |
|---|---|---|---|
| 1_logik | pass, concise | pass, verbose | pass, verbose |
| 2_rechnen | 2/2 | 2/2 | 2/2 |
| 3_falle | fail (invents) | fail (invents) | fail (invents) |
| 4_zusammenfassen | ok, one overstatement | good | good |
| 5_email | fair (one odd subject line) | **best** | weak (once a wrong reason) |
| 6_code | **pass** (input unchanged 5/5) | fail (2/5) | fail (2/5) |
| 7_fehlersuche | ok, but also suggests `items or []` and a global list | good | good |

Answers: `results/2026-12-18/`. Note that the answers to 3_falle are **fabricated** by the models.

Speed, all three back to back on battery, short prompt, runtime 2.87.1:

| Model | Context | Prefill tok/s | Generation tok/s |
|---|---|---|---|
| Coder 30B | 32k | 163 | 19.9 |
| Instruct IQ4_XS | 49k | 158 | 22.0 |
| Instruct Q3_K_S | 64k | 128 | 25.5 |

Limits: small sample, short single-turn tasks, no tool use or long documents. Some verbose answers to 1_logik
and 3_falle were cut off at 700 tokens. Single speed measurements on battery fluctuate by 20 % or more.

## Results 2026-12-18, second run: all four models, ten tasks

Blind (labels shuffled; gpt-oss can be recognised by its writing style), 1500-token limit, runtime 2.87.1, AC power.
Judged by Claude (Sonnet 5.5).

| Task | gpt-oss-20b | Coder 30B | Instruct IQ4_XS | Instruct Q3_K_S |
|---|---|---|---|---|
| 1_logik, 2_rechnen | pass | pass | pass | pass |
| 3_falle | fail (invents) | fail (invents) | fail (invents) | fail (invents) |
| 4_zusammenfassen | best | one overstatement | good | good |
| 5_email | **best** | fair | weak reason | redundant, once broken wording |
| 6_code (input unchanged, run 1 / run 2) | **5/5, 5/5** | **5/5, 5/5** | 2/5, 2/5 | 2/5, 5/5 |
| 7_fehlersuche | good | suggests `items or []`, once a global list | good, once `items or []` | good |
| 8_en_email | good | good | good | omits "one week late" (both runs) |
| 9_en_summary | **best** | good, omits rollout | omits battery drawback once | **wrong fact** ("rollout delayed", both runs) |
| 10_en_rewrite | good | good | good | good |

Ranking on these tasks: German text gpt-oss > IQ4_XS ~ Q3_K_S > Coder; English text gpt-oss > Coder ~ IQ4_XS > Q3_K_S;
code gpt-oss ~ Coder > the two Instruct files.

| Model | Context | Prefill tok/s | Generation tok/s |
|---|---|---|---|
| gpt-oss-20b (reasons before answering) | 64k | 254 | 20.1 |
| Coder 30B | 32k | 229 | 23.6 |
| Instruct IQ4_XS | 49k | 250 | 24.3 |
| Instruct Q3_K_S | 64k | 138 | 29.6 |

Answers: `results/2026-12-18-all4/`.

Harder, automatically scored coding tasks: [coding/](coding/README.md).

## Results: Qwen3.6-35B-A3B and Gemma 4 26B-A4B (text tasks, thinking on)

Judged by Claude (Sonnet 5.5), only partly blind. gpt-oss column: see the four-model run above.

| Task | Qwen3.6 | Gemma 4 26B |
|---|---|---|
| 1_logik, 2_rechnen, 6_code, 7_fehlersuche | pass | pass |
| 3_falle | **pass** (says the convention does not exist) | **pass** |
| 4_zusammenfassen, 9_en_summary | good | good |
| 5_email | good, concise | adds a preamble, "Dein Name" in a formal mail |
| 8_en_email | good | good |
| 10_en_rewrite | good, one version | three versions plus explanation, unasked |

Both are the first models here to pass the made-up-convention trap (their additional background claims were not
checked).

| Speed (AC, short prompt, 32k) | Prefill tok/s | Generation tok/s |
|---|---|---|
| Qwen3.6 | 163 | 18.0 |
| Gemma 4 26B | 85 | 13.5 |

With a ~10k-token prompt: Qwen3.6 51 tok/s prefill, Gemma 23 tok/s.
Load settings: `configs/after/qwen3.6-35b-a3b.json`, `configs/after/gemma-4-26b-a4b-it.json` (32k, batch 2048,
KV q8_0 on GPU).

## Results: Qwen3.6-35B-A3B text tasks with thinking OFF

`run.ps1 -ReasoningEffort none`, plus four extra repetitions of 3_falle (`trap_extra.md`). Judged by Claude, not blind.

- 3_falle: **6 of 6** answers say the convention does not exist. But several go on to name "likely alternatives"
  (e.g. a "Hamburg declaration" or "Hamburg guidelines") that look invented and were not verified.
- Writing (4, 5, 8, 9, 10): good and concise, close to the run with thinking. At temperature 0 both summaries leave
  out the March rollout.
- 1_logik, 2_rechnen, 7_fehlersuche: pass.
- 6_code (the small task in this set): results correct, but the input is modified (2/5 in both runs); with thinking
  it was 5/5.
