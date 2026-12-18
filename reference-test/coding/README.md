# Coding reference test (harder tasks, scored automatically)

Six tasks, three runs each (temperature 0, 0.7, 0.7; top_p 0.8, top_k 20; max 6000 tokens).

```powershell
pwsh -File run_coding.ps1 -Models <model-key>,<other-key> -Out results\<name>
```
```bash
python3 -I check_coding.py results/<name>                    # Linux / WSL
python3 -I reference_solutions.py /tmp/ref && python3 -I check_coding.py /tmp/ref   # validates the tests: 6/6
```

The checker executes model-generated code with an import allow-list, a timeout and no network. It is not a full
sandbox.

| Task | What it checks | Checks |
|---|---|---|
| c1_cache_bugs | fix several bugs in an LRU/TTL cache against a specification | 8 |
| c2_duration | strict parser with many invalid inputs | 8 |
| c3_grid_path | cheapest path on a grid with obstacles, incl. 200x200 | 8 |
| c4_build_order | deterministic topological sort, cycles, 5000-long chain | 9 |
| c5_expression | expression evaluator without `eval` | 8 |
| c6_tool_use | read a config via tool call and change exactly one value | 5 |

## Results run1 (2026-12, runtime llama.cpp Vulkan 2.87.x)

Runs fully solved (all checks passed), of 3:

| Task | gpt-oss-20b (reasoning low) | Qwen3-Coder 30B |
|---|---|---|
| c1_cache_bugs | **3** | 0 |
| c2_duration | **3** | 0 |
| c3_grid_path | **3** | 2 |
| c4_build_order | **2** | 1 |
| c5_expression | 0 | **3** |
| c6_tool_use | 3 | 3 |
| **Total (of 18)** | **14** | **9** |
| Single checks (of 138) | 126 | 113 |
| Total answer time | 574 s | **327 s** |

Raw answers and per-run scores: `results/run1/`.

Limits: small single-file Python tasks and one short tool-use exchange. No multi-file work, no ROS, no long agent
sessions. Three runs per task are few.

## Results run2-medium: gpt-oss-20b with reasoning effort "medium"

Same tasks, `run_coding.ps1 -ReasoningEffort medium`. Run on battery, so times are not comparable with run1; compare tokens.

| Task (runs fully solved of 3) | low (run1) | medium (run2) |
|---|---|---|
| c1_cache_bugs | 3 | 3 |
| c2_duration | 3 | 3 |
| c3_grid_path | 3 | 3 |
| c4_build_order | 2 | 2 |
| c5_expression | 0 | **3** |
| c6_tool_use | 3 | 2 (once wrote the file twice) |
| **Total (of 18)** | 14 | **16** |
| Single checks (of 138) | 126 | 130 |
| Completion tokens, all runs | ~11,100 | ~28,600 (2.6x) |

## Results run3: Qwen3.6-35B-A3B and Gemma 4 26B-A4B with thinking OFF

`run_coding.ps1 -ReasoningEffort none`, AC power, llama.cpp Vulkan 2.87.1.
With thinking on (model default), Qwen3.6 used all 8000 tokens on the first task without producing code (484 s),
so that run was stopped.

| Task (runs fully solved of 3) | Qwen3.6 (UD-Q3_K_M) | Gemma 4 26B (UD-Q4_K_M) |
|---|---|---|
| c1_cache_bugs | 3 | 3 |
| c2_duration | 3 | 3 |
| c3_grid_path | 3 | 3 |
| c4_build_order | 3 | 3 |
| c5_expression | 1 (two runs miss one unary-minus case) | 3 |
| c6_tool_use | 3 | 3 |
| **Total (of 18)** | **16** | **18** |
| Single checks (of 138) | 136 | 138 |
