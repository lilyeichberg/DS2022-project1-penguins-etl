# Penguins ETL

A containerized ETL pipeline for the Palmer Penguins dataset. It reads a penguins CSV, removes rows that have no body mass, converts body mass from grams to kilograms, and writes the average mass and row count for each species and island to `output/summary.csv`.

![Architecture diagram](assets/architecture.svg)

## Pipeline

| Step | Function | What it does |
|---|---|---|
| Extract | `extract(path)` | Reads the input CSV into a pandas DataFrame. |
| Transform | `transform(df)` | Removes rows with no `body_mass_g`, adds `body_mass_kg`, then groups by `species` and `island` to get `avg_body_mass_kg` (rounded to 2 decimals) and `count`. Also returns how many rows were rejected. |
| Load | `load(summary, out_path)` | Writes the summary to CSV. Creates the output folder if it is missing. |

All code is in `src/etl.py`.

## Project layout

```
.
├── Dockerfile
├── requirements.txt
├── pytest.ini
├── src/etl.py            # extract, transform, load, main
├── tests/test_etl.py     # pytest tests
├── data/
│   ├── sample.csv        # small sample input (6 rows, 1 with no body mass)
│   └── penguins.csv      # full Palmer Penguins dataset (344 rows)
├── output/               # pipeline output (mounted from the host)
└── assets/architecture.svg
```

## Requirements

- [Docker](https://docs.docker.com/get-docker/)

Run all commands from the project root folder.

## Build

```bash
docker build -t penguins-etl .
```

## Run the pipeline on the sample data

```bash
docker run --rm -v "$(pwd)/output:/app/output" penguins-etl
```

The `-v` flag mounts the host `output/` folder into the container, so the result is saved on your computer at `output/summary.csv`. Expected console output:

```
Read 6 rows, rejected 1, wrote 3 rows to output/summary.csv
```

Expected `output/summary.csv`:

```
species,island,avg_body_mass_kg,count
Adelie,Dream,3.6,1
Adelie,Torgersen,3.5,2
Gentoo,Biscoe,5.2,2
```

To run the pipeline on the full dataset instead:

```bash
docker run --rm -v "$(pwd)/output:/app/output" penguins-etl \
  python src/etl.py --input data/penguins.csv --output output/full_summary.csv
```

## Run the tests

```bash
docker run --rm penguins-etl python -m pytest -v
```

To run the tests without Docker:

```bash
pip install -r requirements.txt
python -m pytest -v
```

## Data credit

The Palmer Penguins data were collected and made available by Dr. Kristen Gorman and the [Palmer Station, Antarctica LTER](https://pallter.marine.rutgers.edu/), a member of the Long Term Ecological Research Network. The dataset is released under the [CC0 license](https://creativecommons.org/publicdomain/zero/1.0/).

- Horst AM, Hill AP, Gorman KB (2020). *palmerpenguins: Palmer Archipelago (Antarctica) penguin data.* R package version 0.1.0. https://allisonhorst.github.io/palmerpenguins/. doi:10.5281/zenodo.3960218
- Gorman KB, Williams TD, Fraser WR (2014). Ecological sexual dimorphism and environmental variability within a community of Antarctic penguins (genus *Pygoscelis*). *PLoS ONE* 9(3): e90081. https://doi.org/10.1371/journal.pone.0090081

`data/sample.csv` is a small sample in the same format, made for testing.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
