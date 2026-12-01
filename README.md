# Penguins ETL

A containerized ETL pipeline for the Palmer Penguins dataset. It reads a penguins CSV, removes rows that have no body mass, converts body mass from grams to kilograms, and writes the average mass and row count for each species and island to `output/summary.csv`. It can also load the same summary into MongoDB.

![Architecture diagram](assets/architecture.svg)

## Pipeline

| Step | Function | What it does |
|---|---|---|
| Extract | `extract(path)` | Reads the input CSV into a pandas DataFrame. |
| Transform | `transform(df)` | Removes rows with no `body_mass_g`, adds `body_mass_kg`, then groups by `species` and `island` to get `avg_body_mass_kg` (rounded to 2 decimals) and `count`. Also returns how many rows were rejected. |
| Load | `load(summary, out_path)` | Writes the summary to CSV. Creates the output folder if it is missing. |
| Load (optional) | `load_to_mongo(summary, collection)` | Replaces the documents in a MongoDB collection with the summary rows. Runs only when `MONGO_URI` is set. |

All code is in `src/etl.py`. `main()` runs the three steps in order and reports run metrics (see below).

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
├── .env.example          # template for the optional MongoDB settings
└── assets/architecture.svg
```

## Requirements

- [Docker](https://docs.docker.com/get-docker/)

Run all commands from the project root folder.

## Configuration

No configuration is required for the CSV pipeline. The input and output paths have defaults (`data/sample.csv` and `output/summary.csv`), and you can change them with the `--input` and `--output` options.

The optional MongoDB load reads its settings from environment variables. Copy `.env.example` to `.env` and fill in your values. `.env` is listed in `.gitignore` and `.dockerignore`, so your credentials are not committed or built into the image.

| Variable | Default | Meaning |
|---|---|---|
| `MONGO_URI` | (none) | MongoDB connection string with your user name and password. If it is empty or missing, the MongoDB load is skipped. |
| `MONGO_DB` | `penguins` | Database name |
| `MONGO_COLLECTION` | `summary` | Collection name |

## Run the published image (no build)

The image is published to the GitHub Container Registry with the version tag `v1.0.0`, for `linux/amd64` and `linux/arm64`. This command downloads and runs it without a build or a clone. It writes `output/summary.csv` in your current folder:

```bash
docker run --rm -v "$(pwd)/output:/app/output" ghcr.io/lilyeichberg/penguins-etl:v1.0.0
```

Run the tests in the published image:

```bash
docker run --rm ghcr.io/lilyeichberg/penguins-etl:v1.0.0 python -m pytest -v
```

Package page: https://github.com/users/lilyeichberg/packages/container/package/penguins-etl

## Build

```bash
docker build -t penguins-etl .
```

## Run the pipeline on the sample data

```bash
docker run --rm -v "$(pwd)/output:/app/output" penguins-etl
```

The `-v` flag mounts the host `output/` folder into the container, so the result is saved on your computer at `output/summary.csv`. Expected console output (the elapsed time changes from run to run):

```
Read 6 rows, rejected 1, wrote 3 rows to output/summary.csv
Elapsed time: 0.004 s
```

Expected `output/summary.csv`:

```
species,island,avg_body_mass_kg,count
Adelie,Dream,3.6,1
Adelie,Torgersen,3.5,2
Gentoo,Biscoe,5.2,2
```

### Run metrics

Each run prints these metrics, and `main()` also returns them as a dictionary:

| Metric | Meaning | Sample run |
|---|---|---|
| `records_read` | Rows read from the input CSV | 6 |
| `records_rejected` | Rows removed because `body_mass_g` is missing | 1 |
| `records_written` | Summary rows written to the output CSV | 3 |
| `elapsed_seconds` | Time for extract, transform, and load | about 0.004 |

`db_documents_written` is also reported when the MongoDB load runs.

To run the pipeline on the full dataset instead:

```bash
docker run --rm -v "$(pwd)/output:/app/output" penguins-etl \
  python src/etl.py --input data/penguins.csv --output output/full_summary.csv
```

## Load the output into MongoDB (optional)

1. Create the `.env` file:

   ```bash
   cp .env.example .env
   ```

2. Edit `.env` and set `MONGO_URI`. For MongoDB Atlas, use the connection string from the Atlas **Connect** dialog, for example `mongodb+srv://<user>:<password>@<cluster>.mongodb.net/`. Make sure that your IP address is on the Atlas network access list.

3. Run the pipeline with the `.env` file:

   ```bash
   docker run --rm --env-file .env -v "$(pwd)/output:/app/output" penguins-etl
   ```

Expected console output:

```
Read 6 rows, rejected 1, wrote 3 rows to output/summary.csv
Wrote 3 documents to MongoDB collection penguins.summary
Elapsed time: 0.015 s
```

The pipeline still writes `output/summary.csv`. Each run replaces the documents in the collection, so repeated runs do not make duplicates. To check the result with `mongosh`:

```javascript
db.getSiblingDB("penguins").summary.find({}, { _id: 0 })
```

### Test with a local MongoDB in Docker

You do not need an Atlas account to try the MongoDB load. These commands start a local MongoDB server in a container, run the pipeline against it, and then remove the server:

```bash
docker network create etl-net
docker run -d --rm --name etl-mongo --network etl-net \
  -e MONGO_INITDB_ROOT_USERNAME=etluser -e MONGO_INITDB_ROOT_PASSWORD=etlpass mongo:7
# Wait a few seconds for MongoDB to start, then:
docker run --rm --network etl-net \
  -e MONGO_URI=mongodb://etluser:etlpass@etl-mongo:27017/ \
  -v "$(pwd)/output:/app/output" penguins-etl
docker exec etl-mongo mongosh -u etluser -p etlpass --quiet \
  --eval 'db.getSiblingDB("penguins").summary.find({}, {_id: 0}).toArray()'
docker stop etl-mongo && docker network rm etl-net
```

## Publish a new version to GHCR

These are the steps used to publish the image. You need a GitHub token with the `write:packages` scope (`gh auth refresh -h github.com -s write:packages`).

```bash
gh auth token | docker login ghcr.io -u lilyeichberg --password-stdin
docker buildx build --platform linux/amd64,linux/arm64 \
  -t ghcr.io/lilyeichberg/penguins-etl:v1.0.0 \
  -t ghcr.io/lilyeichberg/penguins-etl:latest --push .
```

## Run the tests

```bash
docker run --rm penguins-etl python -m pytest -v
```

pytest reports each test as passed or failed, and the command returns a non-zero exit status if any test fails. The tests use a small, fixed 4-row table (one row has no body mass). The MongoDB tests use [mongomock](https://github.com/mongomock/mongomock), an in-memory fake, so the tests never need a real database:

| Test | Requirement | Expected result |
|---|---|---|
| `test_extract_reads_csv` | Extraction | 4 records with a `body_mass_g` field |
| `test_transform_rejects_missing_body_mass` | Invalid or missing data | 1 row rejected, 3 rows kept |
| `test_transform_converts_grams_to_kg_and_averages` | Transformation | Adelie, Torgersen: 3.5 kg average, count 2 |
| `test_transform_groups_by_species_and_island` | Transformation | 2 summary rows with the 4 expected columns |
| `test_load_writes_csv_and_creates_folder` | Loading | The saved CSV matches the summary exactly |
| `test_main_runs_end_to_end` | Complete pipeline | The output file equals the expected 2-row summary |
| `test_main_reports_run_metrics` | Run metrics | 4 read, 1 rejected, 2 written, elapsed time reported |
| `test_load_to_mongo_inserts_summary_documents` | Database load | 2 documents with the expected fields and values |
| `test_load_to_mongo_replaces_old_documents` | Database load | 2 runs still leave 2 documents |
| `test_main_loads_csv_and_mongo` | Complete pipeline with database | The CSV is written and 2 documents are loaded |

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

## Code credits

- [pandas](https://pandas.pydata.org/) (BSD 3-Clause License) for reading, transforming, and writing the data.
- [PyMongo](https://pymongo.readthedocs.io/) (Apache License 2.0) for the MongoDB load.
- [pytest](https://docs.pytest.org/) (MIT License) for the automated tests.
- [mongomock](https://github.com/mongomock/mongomock) (ISC License) for the in-memory MongoDB used in the tests.
- The official [Python Docker image](https://hub.docker.com/_/python) (`python:3.12-slim`) as the container base.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
