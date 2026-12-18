# LM Studio performance tuning on a Ryzen 6900HX / Radeon 680M laptop

Measured tuning of LM Studio load settings for local models on an AMD laptop with
integrated graphics (UMA). Every change was benchmarked before being kept.
Session date: 2026-11-29. Notes are in German where they came from the session (`PROMPT.md`).

## Hardware and software

| | |
|---|---|
| CPU | AMD Ryzen 9 6900HX, 8 cores / 16 threads |
| GPU | AMD Radeon 680M (iGPU), 8 GB UMA frame buffer |
| RAM | 32 GB DDR5-5600 (23.7 GB visible to Windows) |
| OS | Windows 11 Pro |
| Runtime | LM Studio, llama.cpp Vulkan 2.83.0 |

Models: Gemma 4 E4B (Q4_K_M), gpt-oss-20b (MXFP4), Qwen3-Coder-30B-A3B-Instruct (UD-Q4_K_XL).

## Method

`scripts/bench.ps1` unloads everything, loads the model with its saved defaults (`lms load`),
sends a warm-up request, then two requests with a ~1,300-token prompt and up to 200 output
tokens via `/api/v0/chat/completions`. A random nonce at the start of the prompt defeats the
prompt cache. It reports time to first token, prompt (prefill) tok/s, generation tok/s and RAM/GPU
memory deltas. `scripts/setcfg.ps1` edits a per-model default config
(`~/.lmstudio/.internal/user-concrete-model-default-config/...`); LM Studio picks the change up on the next load.

All tuning runs were done on battery with Windows power mode "Best power efficiency".
The final run was repeated on AC power with "Best performance". Raw numbers: `results/benchmarks.csv`.

## Results

![Tuning before/after on battery](results/chart-tuning.png)

![Power modes after tuning](results/chart-power-modes.png)

Charts are generated from `results/benchmarks.csv` with `python3 scripts/make_charts.py` (needs matplotlib).

Power mode comparison after tuning (prefill / generation tok/s):

| Model | Battery, efficiency | AC, efficiency | AC, balanced | AC, best performance |
|---|---|---|---|---|
| Qwen3-Coder 30B-A3B | 175 / 22.7 | 216 / 24.7 | 203 / 25.1 | 240 / 25.2 |
| gpt-oss-20b | 216 / 18.9 | 321 / 20.6 | 284 / 21.2 | 321 / 21.2 |
| Gemma 4 E4B | 213 / 15.1 | 298 / 18.7 | 301 / 18.5 | 299 / 18.9 |

Tuning before/after:

| Model | Before (battery) | After (battery) | After (AC, best performance) |
|---|---|---|---|
| Qwen3-Coder 30B-A3B | 91 prefill / 13.1 gen tok/s, 4.3 GB RAM free | 175 / 22.7 tok/s, 6.0 GB free | **240 / 25.2 tok/s** |
| gpt-oss-20b | 183 / 19.1 tok/s | ~216 / 18.7–19.0 tok/s | **321 / 21.2 tok/s** |
| Gemma 4 E4B | 213 / 15.1 tok/s | unchanged | **299 / 18.9 tok/s** |

## Changes kept (`configs/before` → `configs/after`)

- **Qwen3-Coder:** physical batch size 128 → 512; KV cache quantized to q8_0 (K and V);
  KV cache offloaded to GPU. Biggest win: +73 % generation, +92 % prefill, ~1.6 GB less RAM.
- **gpt-oss-20b:** physical batch size 256 → 512 (+~18 % prefill).
- **Gemma 4 E4B:** no change; the existing settings were already best.

## Tried and rejected

- Batch size 1024: slower or no gain for all models.
- gpt-oss KV q8_0: saves 0.6 GB but −10 % generation, −15 % prefill.
- Qwen3-Coder KV f16 on GPU: fails to load (out of memory).
- Qwen3-Coder KV q8_0 kept on CPU: saves memory but −16 % generation.
- Gemma CPU-only: −27 % generation, twice the RAM.

## Takeaways for UMA iGPUs

- Keep GPU offload on: the 680M beats the 8 CPU cores even though they share memory bandwidth.
- Physical batch size matters a lot for prefill; 512 was the sweet spot for the larger models.
- For MoE models that spill into shared GPU memory, a q8_0 KV cache **on the GPU** is both faster and smaller.
- Plug in: AC power gives +23–48 % prefill and +9–25 % generation over battery. On AC, the Windows power
  mode (efficiency / balanced / best performance) changes little: generation is within ~3 %, prefill varies
  up to ~18 % with best performance ahead, mostly within run-to-run noise.

## Added 2026-12-14: Qwen3-30B-A3B-Instruct-2507 (Q4_K_M)

Measured on battery ("Best power efficiency"), llama.cpp Vulkan **2.86.1** (newer than the runs above, so
not directly comparable with them), right after a reboot. Short prompt = ~1,300 tokens.

| Short prompt | LM Studio default (ctx 8k) | Tuned (ctx 16k) |
|---|---|---|
| Prefill | 169 tok/s | 170-213 tok/s |
| Generation | 13 tok/s | **22-24 tok/s** |
| RAM free while loaded | 0.3 GB | 5.6-7.5 GB |

Kept (`configs/after/qwen3-30b-a3b-2507.json`): context 16k, full GPU offload, KV cache q8_0 on GPU, batch 512.

- 24k also works and is as fast on short prompts, but slower on a 13.5k-token prompt (80 vs 126 tok/s prefill).
- 28k fails during inference and 32k fails to load with the KV cache on GPU: this model is larger than
  Qwen3-Coder UD-Q4_K_XL, so the Coder's 32k setting does not carry over.
- 32k with the KV cache on CPU works but halves generation speed (11.7 tok/s).
- f16 KV cache fails during inference; batch 256 and 1024 are slower than 512.

The sweep script is `scripts/sweep_qwen3_2507.ps1`. Copy the config to
`user-concrete-model-default-config\qwen\qwen3-30b-a3b-2507.json`; delete that file to return to the defaults.

## Added 2026-12-15: Qwen3-30B-A3B-Instruct-2507, ByteShape Q3_K_S (2.66 bpw, 9.5 GB)

The Q4_K_M file above was replaced by a much smaller quantization, so more of the GPU memory is left for context.
Same conditions as the section above (battery, "Best power efficiency", Vulkan 2.86.1). Short prompt = ~1,300 tokens.
Results fluctuate a lot on battery (the same setting gave 99 to 180 tok/s prefill), so the batch-size
comparison was repeated interleaved (A/B/A/B/A/B).

| Short prompt | Previous config (ctx 49k, KV f16, batch 512) | Tuned (ctx 64k, KV q8_0, batch 2048) |
|---|---|---|
| Prefill | 106-119 tok/s | mean **158** tok/s (142-183) |
| Generation | 21-29 tok/s | **29-30** tok/s |
| RAM free while loaded | ~8 GB | ~9 GB |

Kept (`configs/after/qwen3-30b-a3b-2507-byteshape-q3ks.json`): context 64k, full GPU offload, KV cache q8_0 on GPU,
flash attention, physical and eval batch 2048, 8 threads. Sampling set to the model card's recommendation
(temperature 0.7, top-k 20, top-p 0.8, min-p 0, repeat penalty off).

- Unlike the other models, this one **prefers a large batch**: 2048 beat 512 by ~40 % prefill in three alternating rounds
  (158 vs 113 tok/s mean); 4096 was not better, 128/256 were slower. Generation speed is unaffected.
- Context: 64k, 96k and 128k all load and survive a 22,000-token prompt (prefill drops to ~81 tok/s and generation to
  ~12 tok/s at that length). 128k leaves only ~5 GB of RAM free, so 64k is the default.
- Thread count (4/8/16) and f16 KV cache gave no benefit.
- Only speed and memory were measured, not output quality: a 2.66 bpw file is compressed harder than Q4_K_M.

The sweep script is `scripts/sweep_qwen3_byteshape.ps1`.

## Added 2026-12-18: Qwen3-30B-A3B-Instruct-2507, ByteShape IQ4_XS (3.87 bpw, 13.8 GB)

Measured with llama.cpp Vulkan **2.87.0**, "Best power efficiency". The parameter sweep ran on AC power.
Do not compare these numbers with the sections above (different runtime and power source). Short prompt = ~1,300 tokens.

| Setting (AC, short prompt) | Prefill | Generation |
|---|---|---|
| Previous config (ctx 32k, KV q8_0, batch 2048), two runs | 200-217 tok/s | 24 tok/s |
| Batch 512 / 1024 / 4096 | 177 / 189 / 208 tok/s | 24.5-24.9 tok/s |
| f16 KV cache | 216 tok/s | 24.7 tok/s, ~2 GB more RAM |
| 6 / 12 threads | 207 / 225 tok/s | 24.2 / 24.5 tok/s |
| Context 16k / 32k / 49k | 200-217 tok/s | ~24 tok/s |
| Context 64k | 187 tok/s | 20.2 tok/s |
| Context 96k, 128k | fails to load | |

Kept (`configs/after/qwen3-30b-a3b-2507-byteshape-iq4xs.json`): context 49k, full GPU offload, KV cache q8_0 on GPU,
flash attention, batch 2048, 8 threads, sampling as recommended for the model. The previous settings were already
close to optimal; the changes are the larger context and the sampling defaults. A 22,000-token prompt runs at 49k
(77 tok/s prefill, 11.8 tok/s generation).

**IQ4_XS vs Q3_K_S**, two interleaved rounds **on battery** (IQ4_XS at ctx 32k, Q3_K_S at ctx 64k):
prefill 149-206 vs 91-114 tok/s, generation 21-24 vs 25-26 tok/s. Output quality was not measured.

The sweep script is `scripts/sweep_qwen3_byteshape_iq4.ps1`.

## Cleanup done

- Removed outdated runtimes: CUDA 2.67.0 (no NVIDIA GPU), CPU 2.67.0/2.82.0, Vulkan 2.67.0/2.80.1/2.81.0.
  Kept Vulkan 2.83.0 (active), Vulkan 2.82.0 (rollback), CPU 2.83.0 (fallback).
- Removed default configs of models that were no longer installed.

## Applying / reverting

Copy a file from `configs/after/` over the matching per-model file under
`%USERPROFILE%\.lmstudio\.internal\user-concrete-model-default-config\` (the paths are in the table below)
and reload the model. To revert, use `configs/before/`.

| File | Path under `user-concrete-model-default-config` |
|---|---|
| gemma-4-e4b.json | `google\gemma-4-e4b.json` |
| gpt-oss-20b.json | `openai\gpt-oss-20b.json` |
| qwen3-coder-30b-a3b-instruct.json | `unsloth\Qwen3-Coder-30B-A3B-Instruct-GGUF\Qwen3-Coder-30B-A3B-Instruct-UD-Q4_K_XL.gguf.json` |

## Reference quality test

Seven tasks, scripts and recorded answers for comparing new models: [reference-test/](reference-test/README.md).
