import pytest

from python.generators.run import build
from python.transformations.etl import run
from python.validation.rules import KEY, ORDER, read


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    root = tmp_path_factory.mktemp("etl")
    build(root / "raw", scale=0.02)
    return root, run(root / "raw", root / "out")


def test_every_inbound_row_is_accepted_or_rejected(result):
    _, summary = result
    accepted = sum(c["accepted_inbound"] for c in summary["rows"].values())
    assert accepted + summary["rejected_rows"] == summary["inbound_rows_read"]


def test_output_keys_are_unique(result):
    root, _ = result
    for entity in ORDER:
        keys = [r[KEY[entity]] for r in read(root / "out" / f"{entity}.csv")]
        assert len(keys) == len(set(keys)), entity


def test_output_references_resolve(result):
    root, _ = result
    out = {e: read(root / "out" / f"{e}.csv") for e in ORDER}
    matters = {r["matter_id"]: r["client_id"] for r in out["Matter"]}
    attorneys = {r["attorney_id"] for r in out["Attorney"]}
    assert all(r["matter_id"] in matters and r["attorney_id"] in attorneys
               for r in out["TimeEntry"])
    assert all(matters[r["matter_id"]] == r["client_id"] for r in out["Invoice"])


def test_rerun_gives_identical_files(result):
    root, _ = result
    before = (root / "out" / "TimeEntry.csv").read_bytes()
    run(root / "raw", root / "out")
    assert (root / "out" / "TimeEntry.csv").read_bytes() == before
