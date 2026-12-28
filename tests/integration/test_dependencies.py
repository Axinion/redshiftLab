"""ARM64 dependency imports and exact-ID storage smoke; no scientific experiment."""

import importlib
import platform

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq


def test_reference_dependencies_import():
    for name in (
        "numpy",
        "scipy",
        "pandas",
        "pyarrow",
        "duckdb",
        "sklearn",
        "astropy",
        "astropy_healpix",
        "matplotlib",
        "yaml",
    ):
        importlib.import_module(name)
    assert platform.python_version_tuple()[:2] == ("3", "12")


def test_exact_identifier_survives_parquet_and_duckdb(tmp_path):
    value = 9007199254740993
    table = pa.table({"target_id": pa.array([value], type=pa.int64())})
    path = tmp_path / "synthetic.parquet"
    pq.write_table(table, path)
    assert pq.read_table(path).column("target_id")[0].as_py() == value
    with duckdb.connect(":memory:") as connection:
        connection.execute("SET threads=1")
        result = connection.execute("SELECT target_id FROM read_parquet(?)", [str(path)]).fetchone()
        assert result[0] == value
