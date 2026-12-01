import pandas as pd

from etl import extract, transform, load, main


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


def test_main_runs_end_to_end(tmp_path, capsys):
    in_path = tmp_path / "in.csv"
    out_path = tmp_path / "out.csv"
    make_df().to_csv(in_path, index=False)

    main(str(in_path), str(out_path))

    assert out_path.exists()
    assert "rejected 1" in capsys.readouterr().out
