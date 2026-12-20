"""A product sealed at sdmxlib store schema 2.52 re-seals at this schema without its sources (GH-180).

The catalog under test was sealed by statcatlib 0.22.0 on sdmxlib 0.95
(`tools/make_v252_fixture.py`): ``sealed`` has one live data edition, indexed
with vectors under ``stub-encoder``; ``open`` has a live edition and an
unsealed working copy started under 0.22; ``structure-geo`` holds a codelist
that ``structure-dsd``'s data structure takes. A working copy starts from the
product's live 2.52 edition, upgraded in place in its copy, and the seal
records a live edition at this schema beside the 2.52 one (sharded catalog
spec §9.2).
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import NamedTuple

import duckdb
import pytest
import sdmxlib as sl
from sdmxlib.edition import CANONICAL_FORM, check_edition, read_manifest
from sdmxlib.storage.schema import SCHEMA_VERSION, get_schema_version

import statcatlib as sc
from statcatlib import diagnostics
from statcatlib.store import working_copy
from tests.conftest import unpack_v252

pytestmark = pytest.mark.unit

pytest.importorskip("lancedb", reason="the search index needs statcatlib[search]")

_OLD = "2.52"
_MODEL_NAME = "stub-encoder"
_FLOW = sl.Dataflow.urn_for(agency="V3", id="DF_RAIN", version="1.0")


class _StubEncoder:
    """The fixture's encoder: deterministic unit vectors from the SHA-256 of the text."""

    DIM = 8

    def __init__(self) -> None:
        self.calls = 0

    def encode(self, text: str | list[str]) -> list[float] | list[list[float]]:
        if isinstance(text, list):
            self.calls += len(text)
            return [self._one(t) for t in text]
        self.calls += 1
        return self._one(text)

    def _one(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode()).digest()
        v = [b / 255.0 + 0.01 for b in digest[: self.DIM]]
        norm = math.sqrt(sum(x * x for x in v))
        return [x / norm for x in v]


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return unpack_v252(tmp_path)


def _entries(root: Path, product: str) -> dict[str, tuple[str, str, str | None]]:
    """Each recorded edition's schema, state and previous, by edition id."""
    return {e.edition_id: (e.schema_version, e.state, e.previous) for e in sc.CatalogAdmin.open(root).editions(product)}


def _old(root: Path, product: str) -> Path:
    """The product's one edition at 2.52."""
    [edition] = [k for k, (schema, _, _) in _entries(root, product).items() if schema == _OLD]
    return root / "products" / product / edition


def _columns(edition_dir: Path) -> dict[str, list[str]]:
    """Each table's columns, but the two ``_meta`` tables', which a new edition rewrites."""
    with duckdb.connect(str(edition_dir / "metadata.duckdb"), read_only=True) as conn:
        rows = conn.execute(
            """
            SELECT c.table_schema, c.table_name, c.column_name
            FROM information_schema.columns AS c
            JOIN information_schema.tables AS t USING (table_catalog, table_schema, table_name)
            WHERE c.table_catalog = current_database() AND t.table_type = 'BASE TABLE' AND c.table_name <> '_meta'
            ORDER BY c.table_schema, c.table_name, c.ordinal_position
            """
        ).fetchall()
    found: dict[str, list[str]] = {}
    for schema, table, column in rows:
        found.setdefault(f"{schema}.{table}", []).append(column)
    return found


def _tables(edition_dir: Path, columns: dict[str, list[str]]) -> dict[str, tuple[int, int | None]]:
    """Each table of *columns*: its row count and the sum of the row hashes over those columns."""
    with duckdb.connect(str(edition_dir / "metadata.duckdb"), read_only=True) as conn:
        found: dict[str, tuple[int, int | None]] = {}
        for name, held in columns.items():
            schema, table = name.split(".", 1)
            picked = ", ".join(f't."{column}"' for column in held)
            sql = f'SELECT count(*), sum(hash({picked})::HUGEINT) FROM "{schema}"."{table}" AS t'  # noqa: S608
            row = conn.execute(sql).fetchone()
            assert row is not None
            found[name] = (int(row[0]), None if row[1] is None else int(row[1]))
    return found


def _languages(edition_dir: Path) -> dict[str, tuple[int, int]]:
    """The search index's rows and embedded rows, by language."""
    layout = json.loads((edition_dir / "search" / "index.json").read_text())["languages"]
    return {lang: (one["rows"], one["embedded"]) for lang, one in layout.items()}


def test_the_fixture_is_at_2_52(root: Path) -> None:
    for product in ("sealed", "open", "structure-geo", "structure-dsd"):
        assert {schema for schema, _, _ in _entries(root, product).values()} == {_OLD}
        assert read_manifest(_old(root, product)).schema_version == _OLD


class _Resealed(NamedTuple):
    root: Path
    old: Path
    new: Path
    calls: int


@pytest.fixture(scope="module")
def resealed(tmp_path_factory: pytest.TempPathFactory) -> _Resealed:
    root = unpack_v252(tmp_path_factory.mktemp("reseal"))
    old = _old(root, "sealed")
    model = _StubEncoder()
    with sc.Catalog.create(root, exist_ok=True) as cat:
        wc = cat.product("sealed").working_copy(embedding_model=model)
        assert wc.previous == old.name
        edition = wc.seal()
    return _Resealed(root, old, root / "products" / "sealed" / edition.edition_id, model.calls)


class TestAReseal:
    """``sealed`` re-sealed from its live 2.52 edition, with the product's encoder and nothing else."""

    def test_the_edition_is_at_this_schema_and_names_the_2_52_one_as_previous(self, resealed: _Resealed) -> None:
        manifest = read_manifest(resealed.new)
        assert (manifest.schema_version, manifest.previous) == (SCHEMA_VERSION, resealed.old.name)

    def test_both_editions_are_live_each_at_its_schema(self, resealed: _Resealed) -> None:
        assert _entries(resealed.root, "sealed") == {
            resealed.old.name: (_OLD, "live", None),
            resealed.new.name: (SCHEMA_VERSION, "live", resealed.old.name),
        }

    def test_every_row_is_kept(self, resealed: _Resealed) -> None:
        """Over the 2.52 edition's columns: 2.55 adds ``representation_is_local`` to two tables."""
        columns = _columns(resealed.old)
        before, after = _tables(resealed.old, columns), _tables(resealed.new, columns)
        assert any(count for count, _ in before.values())
        assert after == before

    def test_its_fingerprints_are_not_compared_with_the_form_1_editions(self, resealed: _Resealed) -> None:
        old, new = read_manifest(resealed.old), read_manifest(resealed.new)
        assert (old.canonical_form, new.canonical_form) == ("1", CANONICAL_FORM)
        report = check_edition(resealed.new, at="publish", expect=old)
        assert [(f.check, f.subject) for f in report.findings] == [("expect", "manifest.json")]
        assert "fingerprints at different forms are never compared" in report.findings[0].detail

    def test_a_reader_sees_the_datasets_structures_and_observations(self, resealed: _Resealed) -> None:
        with sc.Catalog.open(resealed.root) as cat:
            view = cat.product("sealed").view()
            assert [d.identifier for d in view.query(sc.OpenDataset).all()] == ["rain"]
            assert view.registry.obs(_FLOW).frame().height == 2

    def test_the_index_keeps_its_options_and_vectors_and_encodes_nothing(self, resealed: _Resealed) -> None:
        assert resealed.calls == 0
        assert _languages(resealed.new) == _languages(resealed.old)
        with sc.Catalog.open(resealed.root) as cat:
            view = cat.product("sealed").view()
            assert view.embedding_model_name == _MODEL_NAME
            assert view.search("rainfall", lang="en").total >= 1
            assert view.codes.find("Quebec", lang="en")


def test_without_the_encoder_the_index_keeps_its_rows_and_drops_its_vectors(root: Path) -> None:
    old = _old(root, "sealed")
    with sc.Catalog.create(root, exist_ok=True) as cat:
        edition = cat.product("sealed").working_copy().seal()
        new = root / "products" / "sealed" / edition.edition_id
    assert {lang: rows for lang, (rows, _) in _languages(new).items()} == {
        lang: rows for lang, (rows, _) in _languages(old).items()
    }
    assert {embedded for _, embedded in _languages(new).values()} == {0}
    with sc.Catalog.open(root) as cat:
        assert cat.product("sealed").view().search("rainfall", lang="en").total >= 1


def test_a_product_with_a_live_edition_at_this_schema_builds_on_it(root: Path) -> None:
    old = _old(root, "sealed")
    with sc.Catalog.create(root, exist_ok=True) as cat:
        first = cat.product("sealed").working_copy(embedding_model=_StubEncoder()).seal()
        wc = cat.product("sealed").working_copy(embedding_model=_StubEncoder())
        assert wc.previous == first.edition_id
        second = wc.seal()
    assert _entries(root, "sealed") == {
        old.name: (_OLD, "live", None),
        first.edition_id: (SCHEMA_VERSION, "superseded", old.name),
        second.edition_id: (SCHEMA_VERSION, "live", first.edition_id),
    }


def test_a_product_with_no_live_edition_starts_empty(root: Path) -> None:
    with sc.Catalog.create(root, exist_ok=True) as cat:
        wc = cat.product("new").working_copy()
        assert wc.previous is None
        assert wc.view().query(sc.OpenDataset).execute().total == 0
        wc.discard()


def test_an_edition_at_a_schema_sdmxlib_cannot_upgrade_is_left_and_the_working_copy_starts_empty(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(working_copy, "UPGRADABLE_FROM", frozenset())
    with sc.Catalog.create(root, exist_ok=True) as cat:
        wc = cat.product("sealed").working_copy()
        assert wc.previous is None
        assert wc.view().query(sc.OpenDataset).execute().total == 0
        wc.discard()


class TestAWorkingCopyLeftBy022:
    """``open``'s unsealed working copy, started under statcatlib 0.22 at 2.52, resumes upgraded in place."""

    def test_it_resumes_at_this_schema_with_its_rows(self, root: Path) -> None:
        old = _old(root, "open")
        with sc.Catalog.create(root, exist_ok=True) as cat:
            wc = cat.product("open").working_copy(resume=True, embedding_model=_StubEncoder())
            assert wc.previous == old.name
            assert sorted(d.identifier for d in wc.view().query(sc.OpenDataset).all()) == ["hail", "snow"]
            meta = wc.registry.edition_dir / "metadata.duckdb"
            wc.close()
        with duckdb.connect(str(meta), read_only=True) as conn:
            assert get_schema_version(conn) == SCHEMA_VERSION

    def test_its_seal_is_live_at_this_schema_on_the_2_52_edition(self, root: Path) -> None:
        old = _old(root, "open")
        model = _StubEncoder()
        with sc.Catalog.create(root, exist_ok=True) as cat:
            edition = cat.product("open").working_copy(resume=True, embedding_model=model).seal()
        assert model.calls == 0
        assert _entries(root, "open")[edition.edition_id] == (SCHEMA_VERSION, "live", old.name)
        with sc.Catalog.open(root) as cat:
            view = cat.product("open").view()
            assert sorted(d.identifier for d in view.query(sc.OpenDataset).all()) == ["hail", "snow"]
            assert view.search("hailfall", lang="en").total == 1


class TestStructureProducts:
    """A structure edition's references resolve in the other structure products' editions at this schema only."""

    def test_one_whose_reference_resolves_only_at_2_52_is_refused(self, root: Path) -> None:
        with sc.Catalog.create(root, exist_ok=True) as cat:
            wc = cat.product("structure-dsd").working_copy()
            with pytest.raises(sc.EditionCheckError, match=r"CL_REGION\(1\.0\) is not in the edition"):
                wc.seal()

    def test_both_sealed_together_are_live_and_the_catalog_verifies(self, root: Path) -> None:
        with sc.Catalog.create(root, exist_ok=True) as cat:
            batch = [cat.product(p).working_copy() for p in ("structure-geo", "structure-dsd")]
            outcomes = cat.seal(batch)
        assert sorted(outcomes.sealed) == ["structure-dsd", "structure-geo"]
        assert outcomes.refused == {}
        for product in ("structure-geo", "structure-dsd"):
            assert sorted(state for _, state, _ in _entries(root, product).values()) == ["live", "live"]
        report = diagnostics.verify_catalog(root)
        assert report.findings == ()
        assert len(report.editions) == 6
