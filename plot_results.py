
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


BASE_DIR = Path(__file__).resolve().parent
RESULT_DIR = BASE_DIR / "results"
GRAPH_DIR = RESULT_DIR / "graphs"

GRAPH_DIR.mkdir(parents=True, exist_ok=True)

with (RESULT_DIR / "results.json").open(
    "r", encoding="utf-8"
) as file:
    data = json.load(file)

bloom = data["bloom_filter"]
cms = data["count_min_sketch"]
truth = data["ground_truth"]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 14,
    "axes.labelsize": 11,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.spines.top": False,
    "axes.spines.right": False,
})

COLORS = ["#93B5D5", "#4472A6", "#193B60"]
MARKERS = ["o", "s", "^"]


def save_graph(filename):
    plt.tight_layout()
    plt.savefig(
        GRAPH_DIR / filename,
        dpi=300,
        bbox_inches="tight"
    )
    plt.close()

    print(f"Saved: {filename}")


def line_graph(
    rows,
    x_key,
    group_key,
    y_key,
    title,
    xlabel,
    ylabel,
    filename,
    multiplier=1,
    log_scale=False
):
    plt.figure(figsize=(9, 5))

    groups = sorted({
        row[group_key] for row in rows
    })

    for i, group in enumerate(groups):
        selected = sorted(
            [
                row for row in rows
                if row[group_key] == group
            ],
            key=lambda row: row[x_key]
        )

        x = [str(row[x_key]) for row in selected]
        y = [
            row[y_key] * multiplier
            for row in selected
        ]

        plt.plot(
            x,
            y,
            marker=MARKERS[i],
            color=COLORS[i],
            linewidth=2,
            markersize=7,
            label=f"{group_key} = {group}"
        )

    if log_scale:
        plt.yscale("log")

    plt.title(title, fontweight="bold", pad=15)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.grid(axis="y", alpha=0.25)
    plt.legend()

    save_graph(filename)


# ========================================
# 1. Bloom Filter - False Positive Rate
# ========================================

line_graph(
    bloom,
    "size_bits",
    "hash_count",
    "false_positive_rate",
    "Bloom Filter: False Positive Rate",
    "Bit Array Size (bits)",
    "False Positive Rate (%)",
    "01_bloom_accuracy.png",
    multiplier=100
)


# ========================================
# 2. Count-Min Sketch - MAE
# ========================================

line_graph(
    cms,
    "width",
    "depth",
    "mae",
    "Count-Min Sketch: Mean Absolute Error",
    "Width",
    "Mean Absolute Error (log scale)",
    "02_cms_accuracy.png",
    log_scale=True
)


# ========================================
# 3. Count-Min Sketch - Relative Error
# ========================================

line_graph(
    cms,
    "width",
    "depth",
    "mean_relative_error",
    "Count-Min Sketch: Mean Relative Error",
    "Width",
    "Mean Relative Error (%) - log scale",
    "03_cms_relative_error.png",
    multiplier=100,
    log_scale=True
)


# ========================================
# 4. Bloom Filter - Memory
# ========================================

line_graph(
    bloom,
    "size_bits",
    "hash_count",
    "memory_mb",
    "Bloom Filter: Memory Usage",
    "Bit Array Size (bits)",
    "Memory Usage (MiB)",
    "04_bloom_memory.png"
)


# ========================================
# 5. Count-Min Sketch - Memory
# ========================================

line_graph(
    cms,
    "width",
    "depth",
    "memory_mb",
    "Count-Min Sketch: Memory Usage",
    "Width",
    "Memory Usage (MiB)",
    "05_cms_memory.png"
)


# ========================================
# 6. Bloom Filter - Processing Time
# ========================================

line_graph(
    bloom,
    "size_bits",
    "hash_count",
    "processing_time_sec",
    "Bloom Filter: Processing Time",
    "Bit Array Size (bits)",
    "Processing Time (seconds)",
    "06_bloom_time.png"
)


# ========================================
# 7. Count-Min Sketch - Processing Time
# ========================================

line_graph(
    cms,
    "width",
    "depth",
    "processing_time_sec",
    "Count-Min Sketch: Processing Time",
    "Width",
    "Processing Time (seconds)",
    "07_cms_time.png"
)


# ========================================
# 8. Bloom Filter - Throughput
# ========================================

line_graph(
    bloom,
    "size_bits",
    "hash_count",
    "throughput",
    "Bloom Filter: Throughput",
    "Bit Array Size (bits)",
    "Records per Second",
    "08_bloom_throughput.png"
)


# ========================================
# 9. Count-Min Sketch - Throughput
# ========================================

line_graph(
    cms,
    "width",
    "depth",
    "throughput",
    "Count-Min Sketch: Throughput",
    "Width",
    "Records per Second",
    "09_cms_throughput.png"
)


# ========================================
# 10. Ground Truth - Memory Comparison
# ========================================

best_bloom = min(
    bloom,
    key=lambda row: row["false_positive_rate"]
)

best_cms = min(
    cms,
    key=lambda row: row["mae"]
)

labels = [
    "Exact Set",
    "Bloom Filter",
    "Exact Dictionary",
    "Count-Min Sketch"
]

memory_values = [
    truth["set_memory_bytes"] / (1024 ** 2),
    best_bloom["memory_mb"],
    truth["dict_memory_bytes"] / (1024 ** 2),
    best_cms["memory_mb"]
]

plt.figure(figsize=(9, 5))

bars = plt.bar(
    labels,
    memory_values,
    color=[
        COLORS[0],
        COLORS[2],
        COLORS[0],
        COLORS[2]
    ],
    width=0.6
)

plt.yscale("log")

for bar, value in zip(bars, memory_values):
    plt.text(
        bar.get_x() + bar.get_width() / 2,
        value * 1.15,
        f"{value:.4f}",
        ha="center",
        fontsize=10
    )

plt.title(
    "Exact vs. Approximate Memory Usage",
    fontweight="bold",
    pad=15
)

plt.ylabel("Memory Usage (MiB) - log scale")
plt.grid(axis="y", alpha=0.25)
plt.ylim(top=max(memory_values) * 2)

save_graph("10_ground_truth_memory.png")


# ========================================
# 11. Bloom Filter - Trade-off
# ========================================

plt.figure(figsize=(9, 5))

for i, k in enumerate([3, 5, 7]):
    selected = sorted(
        [
            row for row in bloom
            if row["hash_count"] == k
        ],
        key=lambda row: row["memory_mb"]
    )

    plt.plot(
        [row["memory_mb"] for row in selected],
        [
            row["false_positive_rate"] * 100
            for row in selected
        ],
        marker=MARKERS[i],
        color=COLORS[i],
        linewidth=2,
        markersize=7,
        label=f"k = {k}"
    )

plt.yscale("log")
plt.title(
    "Bloom Filter: Accuracy-Memory Trade-off",
    fontweight="bold",
    pad=15
)
plt.xlabel("Memory Usage (MiB)")
plt.ylabel("False Positive Rate (%) - log scale")
plt.legend()
plt.grid(alpha=0.25)

save_graph("11_bloom_tradeoff.png")


# ========================================
# 12. Count-Min Sketch - Trade-off
# ========================================

plt.figure(figsize=(9, 5))

for i, depth in enumerate([2, 4, 6]):
    selected = sorted(
        [
            row for row in cms
            if row["depth"] == depth
        ],
        key=lambda row: row["memory_mb"]
    )

    plt.plot(
        [row["memory_mb"] for row in selected],
        [row["mae"] for row in selected],
        marker=MARKERS[i],
        color=COLORS[i],
        linewidth=2,
        markersize=7,
        label=f"Depth = {depth}"
    )

plt.yscale("log")
plt.title(
    "Count-Min Sketch: Accuracy-Memory Trade-off",
    fontweight="bold",
    pad=15
)
plt.xlabel("Memory Usage (MiB)")
plt.ylabel("Mean Absolute Error - log scale")
plt.legend()
plt.grid(alpha=0.25)

save_graph("12_cms_tradeoff.png")


print("=" * 60)
print("All graphs generated successfully.")
print(f"Output directory: {GRAPH_DIR}")
print("=" * 60)
