"""Generate clean comparison charts from real baseline and improved evaluation JSONs."""

from __future__ import annotations

import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
EVAL_DIR = ROOT / "evaluation"
OUT_DIR = ROOT / "assets" / "screenshots"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    base_path = EVAL_DIR / "baseline_summary.json"
    imp_path = EVAL_DIR / "improved_summary.json"
    if not base_path.exists() or not imp_path.exists():
        raise FileNotFoundError("Both baseline_summary.json and improved_summary.json are required.")

    base = json.loads(base_path.read_text(encoding="utf-8"))
    imp = json.loads(imp_path.read_text(encoding="utf-8"))

    # 1. Quality Metrics Comparison (%)
    labels = [
        "Overall\nAccuracy",
        "Easy\nAccuracy",
        "Difficult\nAccuracy",
        "Abstention\n(Unans.)",
        "Retrieval\nHit Rate",
        "Citation\nCorrectness",
        "Unsupported\nClaim Rate",
    ]
    base_vals = [
        base["answer_accuracy_pct"],
        base["easy_accuracy_pct"],
        base["difficult_accuracy_pct"],
        base["abstention_accuracy_pct"],
        base["retrieval_hit_rate_pct"],
        base["citation_correctness_pct"],
        base["unsupported_claim_rate_pct"],
    ]
    imp_vals = [
        imp["answer_accuracy_pct"],
        imp["easy_accuracy_pct"],
        imp["difficult_accuracy_pct"],
        imp["abstention_accuracy_pct"],
        imp["retrieval_hit_rate_pct"],
        imp["citation_correctness_pct"],
        imp["unsupported_claim_rate_pct"],
    ]

    x = np.arange(len(labels))
    width = 0.36
    fig, ax = plt.subplots(figsize=(10.5, 5.2), dpi=160)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    b1 = ax.bar(x - width / 2, base_vals, width, label=f"Baseline ({base['chunk_size']} tok — Retained)", color="#2563EB")
    b2 = ax.bar(x + width / 2, imp_vals, width, label=f"Experiment ({imp['chunk_size']} tok)", color="#94A3B8")

    ax.set_ylabel("Percentage (%)", fontsize=11, color="#0F172A")
    ax.set_title("CampusIQ Benchmark: Baseline vs Improved Chunk Size (25 Questions)", fontsize=13, fontweight="bold", color="#0F172A", pad=14)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.5, color="#1E293B")
    ax.set_ylim(0, 112)
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#E2E8F0")

    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.0f}%", xy=(bar.get_x() + bar.get_width() / 2, h),
                        xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=8, color="#0F172A")

    plt.tight_layout()
    chart1 = OUT_DIR / "eval_comparison_metrics.png"
    fig.savefig(chart1)
    plt.close(fig)

    # 2. Latency & Memory Comparison
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.4), dpi=160)
    fig.patch.set_facecolor("#FFFFFF")

    configs = [f"Baseline\n({base['chunk_size']} tok)", f"Experiment\n({imp['chunk_size']} tok)"]
    ret_lat = [base["avg_retrieval_latency_s"], imp["avg_retrieval_latency_s"]]
    llm_lat = [base["avg_llm_latency_s"], imp["avg_llm_latency_s"]]

    ax1.set_facecolor("#F8FAFC")
    ax1.bar(configs, ret_lat, color="#60A5FA", label="Retrieval (s)")
    ax1.bar(configs, llm_lat, bottom=ret_lat, color="#1E40AF", label="Local LLM (s)")
    ax1.set_ylabel("Average Time (seconds)", color="#0F172A")
    ax1.set_title("Avg Latency Breakdown", fontweight="bold", color="#0F172A")
    ax1.grid(axis="y", linestyle="--", alpha=0.45)
    ax1.set_ylim(0, max(r + l for r, l in zip(ret_lat, llm_lat)) * 1.22)
    ax1.legend(frameon=True, facecolor="#FFFFFF", loc="upper left")
    for idx, (r, l) in enumerate(zip(ret_lat, llm_lat)):
        ax1.text(idx, r + l + 0.08, f"{r + l:.2f}s", ha="center", fontsize=9.5, fontweight="bold", color="#0F172A")

    ax2.set_facecolor("#F8FAFC")
    app_mem = [base["avg_app_rss_mb"], imp["avg_app_rss_mb"]]
    oll_mem = [base["avg_ollama_rss_mb"], imp["avg_ollama_rss_mb"]]
    xm = np.arange(2)
    ax2.bar(xm - 0.18, app_mem, 0.35, color="#38BDF8", label="Python App RSS (MB)")
    ax2.bar(xm + 0.18, oll_mem, 0.35, color="#0F172A", label="Ollama Process RSS (MB)")
    ax2.set_xticks(xm)
    ax2.set_xticklabels(configs)
    ax2.set_ylabel("Memory (MB)", color="#0F172A")
    ax2.set_title("Avg Process Memory (Separate)", fontweight="bold", color="#0F172A")
    ax2.grid(axis="y", linestyle="--", alpha=0.45)
    ax2.set_ylim(0, max(oll_mem) * 1.28)
    ax2.legend(frameon=True, facecolor="#FFFFFF", loc="upper right")

    plt.tight_layout()
    chart2 = OUT_DIR / "eval_latency_memory.png"
    fig.savefig(chart2)
    plt.close(fig)

    print(f"Saved charts:\n - {chart1}\n - {chart2}")


if __name__ == "__main__":
    main()
