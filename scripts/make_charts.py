"""Render the benchmark charts in results/ from results/benchmarks.csv.

Usage: python3 scripts/make_charts.py   (run from the repository root)
"""
import csv
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
rows = list(csv.DictReader(open(ROOT / "results" / "benchmarks.csv", encoding="utf-8")))

MODELS = [("qwen3-coder-30b-a3b", "Qwen3-Coder 30B"), ("gpt-oss-20b", "gpt-oss-20b"), ("gemma-4-e4b", "Gemma 4 E4B")]
METRICS = [("prefill_tok_s", "Prompt processing (tok/s)"), ("gen_tok_s", "Generation (tok/s)")]


def pick(model, metric, pred):
    vals = [float(r[metric]) for r in rows if r["model"] == model and r[metric] and pred(r)]
    if not vals:
        raise ValueError(f"no rows for {model} {metric}")
    return mean(vals)


battery = lambda r: r["power"] == "battery/efficiency"
BEFORE = lambda r: battery(r) and r["variant"].startswith("baseline")
AFTER = {
    "qwen3-coder-30b-a3b": lambda r: battery(r) and r["variant"] == "final (confirm)",
    "gpt-oss-20b": lambda r: battery(r) and r["variant"].startswith("pbs512") and "kv" not in r["variant"],
    "gemma-4-e4b": BEFORE,  # unchanged: the existing settings were kept
}
MODES = [
    ("Battery, efficiency", "#b4b2a9", None),
    ("AC, efficiency", "#85b7eb", "AC/efficiency"),
    ("AC, balanced", "#378add", "AC/balanced"),
    ("AC, best performance", "#185fa5", "AC/best performance"),
]

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#c3c2b7", "axes.labelcolor": "#52514e",
                     "xtick.color": "#52514e", "ytick.color": "#52514e"})


def chart(series, title, out):
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6), facecolor="white")
    n = len(series)
    width = 0.8 / n
    for ax, (metric, label) in zip(axes, METRICS):
        for i, (name, color, fn) in enumerate(series):
            vals = [fn(m, metric) for m, _ in MODELS]
            xs = [j + (i - (n - 1) / 2) * width for j in range(len(MODELS))]
            bars = ax.bar(xs, vals, width * 0.92, color=color, label=name, zorder=2)
            ax.bar_label(bars, labels=[f"{v:.0f}" if metric == "prefill_tok_s" else f"{v:.1f}" for v in vals],
                         fontsize=8 if n <= 2 else 7, color="#52514e", padding=2,
                         rotation=0 if n <= 2 else 90)
        ax.margins(y=0.15)
        ax.set_xticks(range(len(MODELS)), [m[1] for m in MODELS])
        ax.set_title(label, loc="left", fontsize=11, color="#0b0b0b")
        ax.grid(axis="y", color="#e1e0d9", zorder=0)
        ax.tick_params(axis="x", length=0)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, loc="lower center", ncol=n, fontsize=9)
    fig.suptitle(title, x=0.01, ha="left", fontsize=12, color="#0b0b0b")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(ROOT / "results" / out, dpi=150)
    plt.close(fig)


chart([("Before", "#b4b2a9", lambda m, k: pick(m, k, BEFORE)),
       ("After", "#2a78d6", lambda m, k: pick(m, k, AFTER[m]))],
      "Tuning on battery (power mode: best power efficiency)", "chart-tuning.png")

chart([(name, color, (lambda m, k, p=power: pick(m, k, (lambda r: r["power"] == p and r["variant"] == "final")
                                              if p else AFTER[m])))
       for name, color, power in MODES],
      "Power modes after tuning", "chart-power-modes.png")
print("written: results/chart-tuning.png, results/chart-power-modes.png")
