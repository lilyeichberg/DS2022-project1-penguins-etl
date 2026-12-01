import mongomock
import pandas as pd
import pytest

from etl import extract, transform, load, load_to_mongo, main


@pytest.fixture(autouse=True)
def no_real_mongo(monkeypatch):
    # Tests never connect to a real database, even if MONGO_URI is set
    monkeypatch.delenv("MONGO_URI", raising=False)


def make_collection():
    return mongomock.MongoClient()["penguins"]["summary"]


def make_df():
    return pd.DataFrame(
        {
            "species": ["Adelie", "Adelie", "Adelie", "Gentoo"],
            "island": ["Torgersen", "Torgersen", "Dream", "Biscoe"],
            "body_mass_g": [3000, 4000, None, 5000],
        }
    )


def test_extract_reads_csv(tmp_path):
    path = tmp_path / "in.csv"
    make_df().to_csv(path, index=False)

    df = extract(path)

    assert len(df) == 4
    assert "body_mass_g" in df.columns


def test_transform_rejects_missing_body_mass():
    summary, rejected = transform(make_df())

    assert rejected == 1
    assert summary["count"].sum() == 3


def test_transform_converts_grams_to_kg_and_averages():
    summary, _ = transform(make_df())

    row = summary[(summary["species"] == "Adelie") & (summary["island"] == "Torgersen")]
    assert row["avg_body_mass_kg"].iloc[0] == 3.5
    assert row["count"].iloc[0] == 2


def test_transform_groups_by_species_and_island():
    summary, _ = transform(make_df())

    assert list(summary.columns) == ["species", "island", "avg_body_mass_kg", "count"]
    assert len(summary) == 2


def test_load_writes_csv_and_creates_folder(tmp_path):
    summary, _ = transform(make_df())
    out_path = tmp_path / "new_folder" / "summary.csv"

    load(summary, str(out_path))

    assert out_path.exists()
    pd.testing.assert_frame_equal(pd.read_csv(out_path), summary)


def test_main_runs_end_to_end(tmp_path):
    # 4 input rows, 1 with no body mass -> 2 summary rows with known values
    in_path = tmp_path / "in.csv"
    out_path = tmp_path / "out.csv"
    make_df().to_csv(in_path, index=False)

    main(str(in_path), str(out_path))

    expected = pd.DataFrame(
        {
            "species": ["Adelie", "Gentoo"],
            "island": ["Torgersen", "Biscoe"],
            "avg_body_mass_kg": [3.5, 5.0],
            "count": [2, 1],
        }
    )
    pd.testing.assert_frame_equal(pd.read_csv(out_path), expected)


def test_main_reports_run_metrics(tmp_path, capsys):
    # 4 rows read, 1 rejected, 2 summary rows written, elapsed time reported
    in_path = tmp_path / "in.csv"
    out_path = tmp_path / "out.csv"
    make_df().to_csv(in_path, index=False)

    metrics = main(str(in_path), str(out_path))

    assert metrics["records_read"] == 4
    assert metrics["records_rejected"] == 1
    assert metrics["records_written"] == 2
    assert metrics["db_documents_written"] is None
    assert metrics["elapsed_seconds"] >= 0
    out = capsys.readouterr().out
    assert "Read 4 rows, rejected 1, wrote 2 rows" in out
    assert "Elapsed time:" in out


def test_load_to_mongo_inserts_summary_documents():
    # 2 summary rows -> 2 documents with the same fields and values
    summary, _ = transform(make_df())
    collection = make_collection()

    written = load_to_mongo(summary, collection)

    assert written == 2
    doc = collection.find_one({"species": "Adelie", "island": "Torgersen"}, {"_id": 0})
    assert doc == {"species": "Adelie", "island": "Torgersen", "avg_body_mass_kg": 3.5, "count": 2}


def test_load_to_mongo_replaces_old_documents():
    # Running the load twice keeps 2 documents, not 4
    summary, _ = transform(make_df())
    collection = make_collection()

    load_to_mongo(summary, collection)
    written = load_to_mongo(summary, collection)

    assert written == 2
    assert collection.count_documents({}) == 2


def test_main_loads_csv_and_mongo(tmp_path):
    # With a collection, main writes the CSV and the same 2 rows to MongoDB
    in_path = tmp_path / "in.csv"
    out_path = tmp_path / "out.csv"
    make_df().to_csv(in_path, index=False)
    collection = make_collection()

    metrics = main(str(in_path), str(out_path), collection=collection)

    assert out_path.exists()
    assert metrics["db_documents_written"] == 2
    assert collection.count_documents({"species": "Gentoo", "avg_body_mass_kg": 5.0}) == 1
