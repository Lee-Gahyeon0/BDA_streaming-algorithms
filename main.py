
import csv
import json
import platform
import random
import sys
import time

from pathlib import Path
from collections import Counter

from src.bloom_filter import BloomFilter
from src.count_min_sketch import CountMinSketch


BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "ratings.dat"
RESULT_DIR = BASE_DIR / "results"

SEED = 42
QUERY_COUNT = 10000

BLOOM_PARAMS = [
    (4000000, 3),
    (4000000, 5),
    (4000000, 7),
    (8000000, 3),
    (8000000, 5),
    (8000000, 7),
    (16000000, 3),
    (16000000, 5),
    (16000000, 7),
]

CMS_PARAMS = [
    (256, 2),
    (256, 4),
    (256, 6),
    (1024, 2),
    (1024, 4),
    (1024, 6),
    (4096, 2),
    (4096, 4),
    (4096, 6),
]


# ========================================
# 1. Data Stream
# ========================================

def read_stream():
    with DATA_PATH.open("r", encoding="latin-1") as file:
        for line in file:
            user_id, movie_id, rating, timestamp = (
                line.strip().split("::")
            )

            yield int(user_id), int(movie_id)


# ========================================
# 2. Ground Truth
# ========================================

def build_ground_truth():
    exact_set = set()
    exact_frequency = Counter()

    user_ids = set()
    movie_ids = set()

    total_records = 0

    for user_id, movie_id in read_stream():
        exact_set.add((user_id, movie_id))
        exact_frequency[movie_id] += 1

        user_ids.add(user_id)
        movie_ids.add(movie_id)

        total_records += 1

    return (
        exact_set,
        exact_frequency,
        sorted(user_ids),
        sorted(movie_ids),
        total_records,
    )


def build_queries(exact_set, user_ids, movie_ids):
    rng = random.Random(SEED)

    positive_queries = rng.sample(
        sorted(exact_set),
        min(QUERY_COUNT, len(exact_set))
    )

    negative_queries = set()

    while len(negative_queries) < QUERY_COUNT:
        item = (
            rng.choice(user_ids),
            rng.choice(movie_ids)
        )

        if item not in exact_set:
            negative_queries.add(item)

    return positive_queries, sorted(negative_queries)


def deep_size(obj, seen=None):
    if seen is None:
        seen = set()

    obj_id = id(obj)

    if obj_id in seen:
        return 0

    seen.add(obj_id)
    size = sys.getsizeof(obj)

    if isinstance(obj, dict):
        size += sum(
            deep_size(k, seen) + deep_size(v, seen)
            for k, v in obj.items()
        )

    elif isinstance(obj, (set, list, tuple)):
        size += sum(
            deep_size(item, seen)
            for item in obj
        )

    return size


# ========================================
# 3. Bloom Filter Benchmark
# ========================================

def benchmark_bloom(
    size,
    hash_count,
    positive_queries,
    negative_queries,
    total_records
):
    bloom = BloomFilter(size, hash_count)

    start = time.perf_counter()

    for user_id, movie_id in read_stream():
        bloom.add((user_id, movie_id))

    elapsed = time.perf_counter() - start

    tp = 0
    tn = 0
    fp = 0
    fn = 0

    query_start = time.perf_counter()

    for item in positive_queries:
        if bloom.contains(item):
            tp += 1
        else:
            fn += 1

    for item in negative_queries:
        if bloom.contains(item):
            fp += 1
        else:
            tn += 1

    query_time = time.perf_counter() - query_start

    accuracy = (tp + tn) / (tp + tn + fp + fn)
    fpr = fp / (fp + tn)
    fnr = fn / (fn + tp)

    memory = bloom.memory_usage()

    assert fn == 0, "Unexpected false negative."

    return {
        "algorithm": "Bloom Filter",
        "size_bits": size,
        "hash_count": hash_count,
        "TP": tp,
        "TN": tn,
        "FP": fp,
        "FN": fn,
        "accuracy": accuracy,
        "false_positive_rate": fpr,
        "false_negative_rate": fnr,
        "memory_bytes": memory,
        "memory_mb": memory / (1024 ** 2),
        "processing_time_sec": elapsed,
        "query_time_sec": query_time,
        "throughput": total_records / elapsed,
    }


# ========================================
# 4. Count-Min Sketch Benchmark
# ========================================

def benchmark_cms(
    width,
    depth,
    exact_frequency,
    total_records
):
    cms = CountMinSketch(width, depth)

    start = time.perf_counter()

    for user_id, movie_id in read_stream():
        cms.add(movie_id)

    elapsed = time.perf_counter() - start

    absolute_errors = []
    relative_errors = []

    exact_matches = 0
    underestimates = 0

    query_start = time.perf_counter()

    for movie_id, actual in exact_frequency.items():
        estimated = cms.estimate(movie_id)

        error = abs(estimated - actual)

        absolute_errors.append(error)
        relative_errors.append(error / actual)

        if estimated == actual:
            exact_matches += 1

        if estimated < actual:
            underestimates += 1

    query_time = time.perf_counter() - query_start

    mae = sum(absolute_errors) / len(absolute_errors)

    mre = sum(relative_errors) / len(relative_errors)

    memory = cms.memory_usage()

    assert underestimates == 0, "Unexpected underestimate."

    return {
        "algorithm": "Count-Min Sketch",
        "width": width,
        "depth": depth,
        "mae": mae,
        "mean_relative_error": mre,
        "max_absolute_error": max(absolute_errors),
        "exact_match_rate": (
            exact_matches / len(exact_frequency)
        ),
        "underestimate_count": underestimates,
        "memory_bytes": memory,
        "memory_mb": memory / (1024 ** 2),
        "processing_time_sec": elapsed,
        "query_time_sec": query_time,
        "throughput": total_records / elapsed,
    }


# ========================================
# 5. Save Results
# ========================================

def save_csv(filename, rows):
    path = RESULT_DIR / filename

    with path.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys())
        )

        writer.writeheader()
        writer.writerows(rows)


# ========================================
# 6. Main
# ========================================

def main():
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_PATH}"
        )

    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("Streaming Algorithms Benchmark")
    print("=" * 60)

    print("\n[1] Building ground truth...")

    start = time.perf_counter()

    (
        exact_set,
        exact_frequency,
        user_ids,
        movie_ids,
        total_records,
    ) = build_ground_truth()

    ground_truth_time = time.perf_counter() - start

    print(f"Total records: {total_records:,}")
    print(f"Unique user-movie pairs: {len(exact_set):,}")
    print(f"Unique movies: {len(exact_frequency):,}")

    assert total_records >= 100000

    set_memory = deep_size(exact_set)
    dict_memory = deep_size(exact_frequency)

    positive_queries, negative_queries = build_queries(
        exact_set,
        user_ids,
        movie_ids
    )

    bloom_results = []
    cms_results = []

    print("\n[2] Bloom Filter Benchmark")

    for size, hash_count in BLOOM_PARAMS:
        result = benchmark_bloom(
            size,
            hash_count,
            positive_queries,
            negative_queries,
            total_records
        )

        bloom_results.append(result)

        print(
            f"m={size:,}, k={hash_count} | "
            f"FPR={result['false_positive_rate']:.4%} | "
            f"FN={result['FN']} | "
            f"Memory={result['memory_mb']:.4f} MiB | "
            f"Time={result['processing_time_sec']:.4f}s"
        )

    print("\n[3] Count-Min Sketch Benchmark")

    for width, depth in CMS_PARAMS:
        result = benchmark_cms(
            width,
            depth,
            exact_frequency,
            total_records
        )

        cms_results.append(result)

        print(
            f"w={width}, d={depth} | "
            f"MAE={result['mae']:.4f} | "
            f"MRE={result['mean_relative_error']:.4%} | "
            f"Memory={result['memory_mb']:.4f} MiB | "
            f"Time={result['processing_time_sec']:.4f}s"
        )

    final_results = {
        "environment": {
            "python_version": platform.python_version(),
            "os": platform.platform(),
            "processor": platform.processor(),
        },
        "dataset": {
            "name": "MovieLens 1M",
            "total_records": total_records,
            "unique_pairs": len(exact_set),
            "unique_users": len(user_ids),
            "unique_movies": len(movie_ids),
        },
        "ground_truth": {
            "set_memory_bytes": set_memory,
            "dict_memory_bytes": dict_memory,
            "processing_time_sec": ground_truth_time,
        },
        "experiment": {
            "seed": SEED,
            "positive_queries": len(positive_queries),
            "negative_queries": len(negative_queries),
        },
        "bloom_filter": bloom_results,
        "count_min_sketch": cms_results,
    }

    with (RESULT_DIR / "results.json").open(
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(final_results, file, indent=4)

    save_csv("bloom_filter.csv", bloom_results)
    save_csv("count_min_sketch.csv", cms_results)

    print("\n[4] Results saved successfully.")
    print(f"Output directory: {RESULT_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()
