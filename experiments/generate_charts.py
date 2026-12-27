"""
experiments/generate_charts.py

Generates publication-grade PNG charts from measured JSON/CSV outputs in
experiments/results/ using matplotlib.

Run with system Python (where matplotlib is installed):
    python experiments/generate_charts.py
"""

import json
from pathlib import Path
import matplotlib.pyplot as plt

REPO_ROOT = Path(__file__).resolve().parent.parent
RESULTS_JSON = REPO_ROOT / "experiments" / "results" / "all_experiments.json"
CHARTS_DIR = REPO_ROOT / "experiments" / "charts"
CHARTS_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    with open(RESULTS_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    plt.style.use("seaborn-v0_8-whitegrid")

    # 1. Scalability Latency Chart (Baseline vs Optimized Matching + Recommendations)
    scal = data["experiment_1_scalability"]
    ns = [row["n_volunteers"] for row in scal]
    base_p50 = [row["baseline_p50_ms"] for row in scal]
    opt_p50 = [row["optimized_p50_ms"] for row in scal]
    opt_p95 = [row["optimized_p95_ms"] for row in scal]
    rec_p50 = [row["recommendation_p50_ms"] for row in scal]

    fig, ax = plt.subplots(figsize=(8.5, 5))
    ax.plot(ns, base_p50, marker="o", linewidth=2, label="Unfiltered Baseline Scan (p50)")
    ax.plot(ns, opt_p50, marker="s", linewidth=2, label="Optimized Matching Engine (p50)")
    ax.plot(ns, opt_p95, marker="^", linestyle="--", linewidth=1.8, label="Optimized Matching Engine (p95)")
    ax.plot(ns, rec_p50, marker="d", linewidth=2, label="Batch Recommendation Engine (p50)")
    ax.set_title("Matching & Recommendation Latency vs Volunteer Registry Scale (N)")
    ax.set_xlabel("Registered Volunteers (N)")
    ax.set_ylabel("Latency (ms)")
    ax.set_xscale("log")
    ax.set_xticks(ns)
    ax.set_xticklabels([str(n) for n in ns])
    ax.legend()
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "scalability_latency.png", dpi=180)
    plt.close(fig)

    # 2. Eligibility Violations & Precision Comparison
    corr = data["experiment_2_correctness"]
    methods = [r["method"] for r in corr]
    precisions = [r["precision"] * 100.0 for r in corr]
    recalls = [r["recall"] * 100.0 for r in corr]
    violations = [r["violation_rate_pct"] for r in corr]

    x = range(len(methods))
    width = 0.25
    fig, ax = plt.subplots(figsize=(8.5, 5))
    ax.bar([i - width for i in x], precisions, width=width, label="Precision (%)")
    ax.bar(list(x), recalls, width=width, label="Recall (%)")
    ax.bar([i + width for i in x], violations, width=width, label="Eligibility Violation Rate (%)")
    ax.set_xticks(list(x))
    ax.set_xticklabels(methods, rotation=10, ha="right")
    ax.set_ylim(0, 110)
    ax.set_ylabel("Percentage (%)")
    ax.set_title("Matching Eligibility Correctness vs Baselines (N=500, Seed=42)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "eligibility_violations_comparison.png", dpi=180)
    plt.close(fig)

    # 3. Scoring-Weight Sensitivity Chart
    sens = data["experiment_3_weight_sensitivity"]
    labels = [r["profile"] for r in sens]
    taus = [r["kendall_tau_b"] for r in sens]
    top5 = [r["top5_overlap_pct"] / 100.0 for r in sens]

    fig, ax = plt.subplots(figsize=(8.5, 5))
    x3 = range(len(labels))
    w3 = 0.35
    ax.bar([i - w3 / 2 for i in x3], taus, width=w3, label="Kendall's tau-b")
    ax.bar([i + w3 / 2 for i in x3], top5, width=w3, label="Top-5 Overlap Ratio")
    ax.set_xticks(list(x3))
    ax.set_xticklabels(labels, rotation=15, ha="right")
    ax.set_ylim(0, 1.15)
    ax.set_ylabel("Correlation / Overlap (0 to 1)")
    ax.set_title("Scoring-Weight Sensitivity Relative to Production (40/25/15/20)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "weight_sensitivity.png", dpi=180)
    plt.close(fig)

    # 4. API Concurrency & Throughput Chart
    conc = data["experiment_4_concurrency"]
    workers = [r["concurrency_workers"] for r in conc]
    rps = [r["throughput_rps"] for r in conc]
    p95_api = [r["p95_ms"] for r in conc]

    fig, ax1 = plt.subplots(figsize=(8.5, 5))
    ax2 = ax1.twinx()
    l1 = ax1.plot(workers, rps, marker="o", color="#2563eb", linewidth=2, label="Throughput (req/s)")
    l2 = ax2.plot(workers, p95_api, marker="s", color="#ea580c", linestyle="--", linewidth=2, label="p95 Latency (ms)")
    ax1.set_xlabel("Concurrent Worker Threads")
    ax1.set_ylabel("Throughput (req/s)", color="#2563eb")
    ax2.set_ylabel("p95 Latency (ms)", color="#ea580c")
    ax1.set_xticks(workers)
    ax1.set_title("API Mixed Workload Throughput & p95 Latency vs Concurrency")
    lines = l1 + l2
    ax1.legend(lines, [l.get_label() for l in lines], loc="upper left")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "api_concurrency_throughput.png", dpi=180)
    plt.close(fig)

    pg_json = REPO_ROOT / "experiments" / "results" / "pg_all_experiments.json"
    if pg_json.exists():
        with open(pg_json, "r", encoding="utf-8") as pf:
            pg = json.load(pf)

        pg_scal = pg["experiment_1_pg_scalability"]
        p_ns = [r["n_volunteers"] for r in pg_scal]
        p_base = [r["baseline_p50_ms"] for r in pg_scal]
        p_opt = [r["optimized_p50_ms"] for r in pg_scal]
        p_opt95 = [r["optimized_p95_ms"] for r in pg_scal]
        p_rec = [r["recommendation_p50_ms"] for r in pg_scal]

        fig, ax = plt.subplots(figsize=(8.5, 5))
        ax.plot(p_ns, p_base, marker="o", linewidth=2, label="PG Unfiltered Baseline (p50)")
        ax.plot(p_ns, p_opt, marker="s", linewidth=2, label="PG Optimized Matching (p50)")
        ax.plot(p_ns, p_opt95, marker="^", linestyle="--", linewidth=1.8, label="PG Optimized Matching (p95)")
        ax.plot(p_ns, p_rec, marker="d", linewidth=2, label="PG Batch Recommendations (p50)")
        ax.plot(ns, opt_p50, marker="x", linestyle=":", linewidth=1.8, label="SQLite Optimized Matching (p50)")
        ax.set_title("PostgreSQL 17.9 vs SQLite Matching Latency Scaling (N=100..10000)")
        ax.set_xlabel("Registered Volunteers (N)")
        ax.set_ylabel("Latency (ms)")
        ax.set_xscale("log")
        ax.set_xticks(p_ns)
        ax.set_xticklabels([str(n) for n in p_ns])
        ax.legend()
        fig.tight_layout()
        fig.savefig(CHARTS_DIR / "pg_vs_sqlite_scalability.png", dpi=180)
        plt.close(fig)

        pg_conc = pg["experiment_4_pg_tcp_concurrency"]
        cw = [r["concurrency_workers"] for r in pg_conc]
        crps = [r["throughput_rps"] for r in pg_conc]
        cp95 = [r["p95_ms"] for r in pg_conc]

        fig, ax1 = plt.subplots(figsize=(8.5, 5))
        ax2 = ax1.twinx()
        l1 = ax1.plot(cw, crps, marker="o", color="#16a34a", linewidth=2, label="PG Live TCP Throughput (req/s)")
        l2 = ax2.plot(cw, cp95, marker="s", color="#dc2626", linestyle="--", linewidth=2, label="PG Live TCP p95 Latency (ms)")
        ax1.set_xlabel("Concurrent HTTP Worker Threads")
        ax1.set_ylabel("Throughput (req/s)", color="#16a34a")
        ax2.set_ylabel("p95 Latency (ms)", color="#dc2626")
        ax1.set_xticks(cw)
        ax1.set_title("PostgreSQL 17.9 + Uvicorn Live TCP Throughput & p95 Latency")
        lines = l1 + l2
        ax1.legend(lines, [l.get_label() for l in lines], loc="upper right")
        fig.tight_layout()
        fig.savefig(CHARTS_DIR / "pg_api_concurrency_throughput.png", dpi=180)
        plt.close(fig)

    print("Charts generated cleanly in:", CHARTS_DIR)


if __name__ == "__main__":
    main()
