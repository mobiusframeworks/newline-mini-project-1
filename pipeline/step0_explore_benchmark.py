"""STEP 0 (homework before coding): look at the benchmark.

Downloads dipenbhuva/home-diy-repair-qa, prints its columns, its category counts, and
3 sample items, then saves the category counts to data/benchmark_distribution.json
(Step 2 uses that file).

Usage:
    python -m pipeline.step0_explore_benchmark
"""

from datasets import concatenate_datasets, load_dataset

from pipeline import config
from pipeline.utils import write_json


def main() -> None:
    splits = load_dataset(config.BENCHMARK_DATASET)
    ds = concatenate_datasets(list(splits.values()))  # train + eval = the full 5,000
    df = ds.to_pandas()
    print(f"Rows: {len(df)}\nColumns: {list(df.columns)}\n")

    cat_col = next((c for c in df.columns if "categor" in c.lower()), None)
    if cat_col:
        counts = df[cat_col].value_counts()
        print("Category counts:\n", counts, "\n")
        write_json(config.DATA_DIR / "benchmark_distribution.json", {
            "dataset": config.BENCHMARK_DATASET,
            "column": cat_col,
            "counts": counts.to_dict(),
            "shares": (counts / counts.sum()).round(4).to_dict(),
        })
    else:
        print("No category column found; check the column list above.")

    for _, row in df.sample(3, random_state=0).iterrows():
        print("-" * 80)
        for col in df.columns:
            print(f"{col}: {str(row[col])[:400]}")
    if "answer" in df.columns:
        print("\nAnswer length (chars):\n", df["answer"].str.len().describe().round(0))


if __name__ == "__main__":
    main()
