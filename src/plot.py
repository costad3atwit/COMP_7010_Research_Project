"""Plot benchmark results from results.csv.

Reads results.csv from the project root and writes PNGs to plots/.

Usage:
    python src/plot.py
"""

import csv
import math
import os
import statistics
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")  # write files only, no window
import matplotlib.pyplot as plt

# Fixed color and style per algorithm, so every figure uses the same encoding.
# Quicksort variants are solid lines; mergesort and heapsort are dashed.
STYLES = {
    "quicksort_first":    {"color": "#257de0", "marker": "o", "linestyle": "-"},
    "quicksort_last":     {"color": "#f47230", "marker": "s", "linestyle": "-"},
    "quicksort_random":   {"color": "#00b894", "marker": "^", "linestyle": "-"},
    "quicksort_midpoint": {"color": "#f2a600", "marker": "D", "linestyle": "-"},
    "quicksort_median3":  {"color": "#ee7fac", "marker": "v", "linestyle": "-"},
    "mergesort":          {"color": "#008a17", "marker": "P", "linestyle": "--"},
    "heapsort":           {"color": "#6a4ce2", "marker": "X", "linestyle": "--"},
}
PROJECT_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RESULTS_PATH = os.path.join(PROJECT_ROOT, "results.csv")
OUT_DIR = os.path.join(PROJECT_ROOT, "graphs")

ALGORITHM_ORDER = list(STYLES)
PATTERNS = ["sawtooth", "stagger", "plateau", "shuffle"]
INPUT_ORDER = ["random", "sorted", "backwards", "equal", "duplicates"] + PATTERNS
QUICKSORTS = [a for a in ALGORITHM_ORDER if a.startswith("quicksort")]


def load_results(path):
    """Read results.csv and return its rows."""
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["status"] != "ok":
                continue  # skipped (over time budget) or errored runs
            rows.append({
                "algorithm": r["algorithm"],
                "input": r["input"],
                "size": int(r["size"]),
                "wall_ns": int(r["wall_ns"]),
                "cpu_ns": int(r["cpu_ns"]),
                "comparisons": int(r["comparisons"]),
                "swaps": int(r["swaps"]),
            })
    return rows


def median_by_size(rows, metric):
    """Group rows by (algorithm, input, size) and return the median of `metric`."""
    groups = defaultdict(list)
    for r in rows:
        groups[(r["algorithm"], r["input"], r["size"])].append(r[metric])
    return {key: statistics.median(vals) for key, vals in groups.items()}


def _series(medians, algorithm, input_name):
    """Sorted (sizes, values) for one algorithm on one input."""
    points = sorted((n, v) for (a, i, n), v in medians.items()
                    if a == algorithm and i == input_name)
    return [n for n, _ in points], [v for _, v in points]


def _inputs_present(medians):
    present = {i for (_, i, _) in medians}
    return [i for i in INPUT_ORDER if i in present]


def _new_figure():
    return plt.subplots(figsize=(8, 5.5))


def _style_axes(ax, title):
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title(title)
    ax.grid(True, which="major", color="#e0e0e0", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def _save(fig, ax, out_dir, filename, legend_cols=1):
    ax.legend(loc="upper left", ncol=legend_cols, frameon=False, fontsize=9)
    fig.tight_layout()
    path = os.path.join(out_dir, filename)
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print(f"wrote {path}")


def plot_time_vs_n(medians, out_dir):
    """Median wall time vs. n on log-log axes, one line per algorithm.
    One figure per input type: time_vs_n_<input>.png."""
    for input_name in _inputs_present(medians):
        fig, ax = _new_figure()
        for alg in ALGORITHM_ORDER:
            sizes, ns = _series(medians, alg, input_name)
            if sizes:
                ax.plot(sizes, [v / 1e6 for v in ns], label=alg,
                        linewidth=2, markersize=7, **STYLES[alg])
        _style_axes(ax, f"Running time vs. input size: {input_name} input\n"
                        "(a line that stops early went over the time budget)")
        ax.set_xlabel("input size n")
        ax.set_ylabel("median wall time (ms)")
        _save(fig, ax, out_dir, f"time_vs_n_{input_name}.png")


def plot_comparisons(medians, out_dir):
    """Comparison counts per algorithm against n log2 n and n^2 / 2.
    One figure per input type: comparisons_<input>.png."""
    all_sizes = sorted({n for (_, _, n) in medians})
    for input_name in _inputs_present(medians):
        fig, ax = _new_figure()
        for alg in ALGORITHM_ORDER:
            sizes, counts = _series(medians, alg, input_name)
            if sizes:
                ax.plot(sizes, counts, label=alg,
                        linewidth=2, markersize=7, **STYLES[alg])
        ax.plot(all_sizes, [n * math.log2(n) for n in all_sizes],
                color="#666666", linestyle=":", linewidth=1.5, label="n log₂ n")
        ax.plot(all_sizes, [n * n / 2 for n in all_sizes],
                color="#191919", linestyle=":", linewidth=1.5, label="n² / 2")
        _style_axes(ax, f"Comparisons vs. input size: {input_name} input")
        ax.set_xlabel("input size n")
        ax.set_ylabel("median comparisons")
        _save(fig, ax, out_dir, f"comparisons_{input_name}.png")


def plot_patterns(medians, out_dir):
    """Quicksort variants on each Bentley & McIlroy pattern (solid) vs. the same
    variants on random input (dotted). One figure per pattern: <pattern>_vs_random.png."""
    present = {i for (_, i, _) in medians}
    for pattern in PATTERNS:
        if pattern not in present:
            print(f"skip {pattern} plot: no '{pattern}' rows in the results yet")
            continue

        fig, ax = _new_figure()
        for alg in QUICKSORTS:
            style = STYLES[alg]
            for input_name, linestyle, width in ((pattern, "-", 2), ("random", ":", 1.5)):
                sizes, ns = _series(medians, alg, input_name)
                if sizes:
                    ax.plot(sizes, [v / 1e6 for v in ns], label=f"{alg} ({input_name})",
                            color=style["color"], marker=style["marker"],
                            linestyle=linestyle, linewidth=width, markersize=6)
        _style_axes(ax, f"Quicksort variants: {pattern} input (solid) vs. random input (dotted)")
        ax.set_xlabel("input size n")
        ax.set_ylabel("median wall time (ms)")
        _save(fig, ax, out_dir, f"{pattern}_vs_random.png", legend_cols=2)


def main():
    rows = load_results(RESULTS_PATH)
    if not rows:
        raise SystemExit(f"no successful runs found in {RESULTS_PATH}")
    os.makedirs(OUT_DIR, exist_ok=True)

    wall = median_by_size(rows, "wall_ns")
    comparisons = median_by_size(rows, "comparisons")

    plot_time_vs_n(wall, OUT_DIR)
    plot_comparisons(comparisons, OUT_DIR)
    plot_patterns(wall, OUT_DIR)


if __name__ == "__main__":
    main()
