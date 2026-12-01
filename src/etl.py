import argparse
import os

import pandas as pd


def extract(path):
    return pd.read_csv(path)


def transform(df):
    total_rows = len(df)

    # Transformation 1: reject rows with missing body mass
    df = df.dropna(subset=["body_mass_g"])
    rejected = total_rows - len(df)

    # Transformation 2: convert grams to kilograms
    df = df.assign(body_mass_kg=df["body_mass_g"] / 1000)

    # Summary: average mass and count by species and island
    summary = (
        df.groupby(["species", "island"], as_index=False)
        .agg(avg_body_mass_kg=("body_mass_kg", "mean"), count=("body_mass_kg", "size"))
    )
    summary["avg_body_mass_kg"] = summary["avg_body_mass_kg"].round(2)

    return summary, rejected


def load(summary, out_path):
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    summary.to_csv(out_path, index=False)


def main(input_path, output_path):
    df = extract(input_path)
    summary, rejected = transform(df)
    load(summary, output_path)
    print(f"Read {len(df)} rows, rejected {rejected}, wrote {len(summary)} rows to {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Penguins ETL pipeline")
    parser.add_argument("--input", default="data/sample.csv")
    parser.add_argument("--output", default="output/summary.csv")
    args = parser.parse_args()
    main(args.input, args.output)