import pandas as pd

def extract(path):
    return pd.read_csv(path)

if __name__ == "__main__":
    df = extract("data/penguins.csv")
    print(df.shape)