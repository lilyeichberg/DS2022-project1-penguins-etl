import argparse
import os
import time

import pandas as pd
from pymongo import MongoClient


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


def load_to_mongo(summary, collection):
    # Replace the collection contents so repeated runs do not add duplicates
    collection.delete_many({})
    if not summary.empty:
        collection.insert_many(summary.to_dict("records"))
    return collection.count_documents({})


def get_mongo_collection():
    # Credentials come from environment variables, never from the code
    uri = os.environ.get("MONGO_URI")
    if not uri:
        return None
    client = MongoClient(uri, serverSelectionTimeoutMS=10000)
    db = client[os.environ.get("MONGO_DB", "penguins")]
    return db[os.environ.get("MONGO_COLLECTION", "summary")]


def main(input_path, output_path, collection=None):
    start = time.perf_counter()
    df = extract(input_path)
    summary, rejected = transform(df)
    load(summary, output_path)

    # Optional: also load the summary into MongoDB when MONGO_URI is set
    if collection is None:
        collection = get_mongo_collection()
    db_written = load_to_mongo(summary, collection) if collection is not None else None
    elapsed = time.perf_counter() - start

    # Run metrics: records read, rejected, and written, plus elapsed time
    metrics = {
        "records_read": len(df),
        "records_rejected": rejected,
        "records_written": len(summary),
        "db_documents_written": db_written,
        "elapsed_seconds": round(elapsed, 3),
    }
    print(f"Read {len(df)} rows, rejected {rejected}, wrote {len(summary)} rows to {output_path}")
    if db_written is not None:
        print(f"Wrote {db_written} documents to MongoDB collection {collection.full_name}")
    print(f"Elapsed time: {metrics['elapsed_seconds']:.3f} s")
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Penguins ETL pipeline")
    parser.add_argument("--input", default="data/sample.csv")
    parser.add_argument("--output", default="output/summary.csv")
    args = parser.parse_args()
    main(args.input, args.output)