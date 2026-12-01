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


if __name__ == "__main__":
    df = extract("data/penguins.csv")
    summary, rejected = transform(df)
    print(summary)
    print("Rejected rows:", rejected)