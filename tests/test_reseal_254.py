"""A CODR catalog sealed at store schema 2.54, canonical form 1, re-seals at 2.55 and form 2 (GH-185).

The catalog under test was sealed by statcatlib 0.23.1 on sdmxlib 0.96.2
(`tools/make_v254_fixture.py`): the three CODR structure products, the data
product ``table-a``, whose codelists are cut to partials that record a
``partial_of`` at form 1, and ``table-b``, a working copy filled under 0.23.1
and left unsealed. sdmxlib 0.100.1 carries no form 1 ``partial_of`` into a
form 2 manifest, so the seal recomputes each partial's ``partial_of`` against
the structure editions at form 2 (`working_copy.recut_partials`). The
structure products are therefore sealed again first.
"""

from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

import pytest
from sdmxlib.edition import CANONICAL_FORM, Manifest, read_manifest
from sdmxlib.inventory import FullInventory, local_fetch
from sdmxlib.storage.schema import SCHEMA_VERSION

import statcatlib as sc
from statcatlib import diagnostics
from statcatlib.store.cross_product import cited_structures
from statcatlib.store.inventory import InventoryWriter
from statcatlib.testing import STRUCTURE_PRODUCTS
from tests.conftest import unpack_v254

pytestmark = pytest.mark.integration

_OLD = "2.54"


def _full(root: Path) -> FullInventory:
    return FullInventory(local_fetch(root)).refresh()


def _manifests(root: Path, product_id: str) -> dict[str, Manifest]:
    """Each recorded edition's manifest, by store schema."""
    return {
        e.schema_version: read_manifest(root / "products" / product_id / e.edition_id)
        for e in _full(root).entries(product_id)
    }


def _cuts(manifest: Manifest) -> dict[str, str | None]:
    """Each partial's ``partial_of``, by URN."""
    return {a.urn: a.partial_of for a in manifest.artefacts if a.partial}


def _homes(root: Path) -> dict[str, str]:
    """Each full artefact's fingerprint in the structure editions at this schema, by URN."""
    found: dict[str, str] = {}
    for product_id in STRUCTURE_PRODUCTS:
        found |= {a.urn: a.fingerprint for a in _manifests(root, product_id)[SCHEMA_VERSION].artefacts}
    return found


def _seal_structures(cat: sc.Catalog) -> None:
    outcomes = cat.seal([cat.product(p).working_copy() for p in STRUCTURE_PRODUCTS])
    assert outcomes.refused == {}


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return unpack_v254(tmp_path)


def test_the_fixture_is_at_2_54_and_form_1(root: Path) -> None:
    for product_id in (*STRUCTURE_PRODUCTS, "table-a"):
        [manifest] = _manifests(root, product_id).values()
        assert (manifest.schema_version, manifest.canonical_form) == (_OLD, "1")
    [old] = _manifests(root, "table-a").values()
    assert _cuts(old), "table-a holds partials"
    assert all(_cuts(old).values()), "each records a partial_of"


class _Resealed(NamedTuple):
    root: Path
    old: Manifest
    new: Manifest


@pytest.fixture(scope="module")
def resealed(tmp_path_factory: pytest.TempPathFactory) -> _Resealed:
    """The structure products sealed again in one batch, then ``table-a`` from its 2.54 edition alone."""
    root = unpack_v254(tmp_path_factory.mktemp("reseal"))
    with sc.Catalog.create(root, exist_ok=True) as cat:
        _seal_structures(cat)
        cat.product("table-a").working_copy().seal()
    manifests = _manifests(root, "table-a")
    return _Resealed(root, manifests[_OLD], manifests[SCHEMA_VERSION])


class TestStructuresThenData:
    def test_the_new_edition_is_at_this_schema_and_form_on_the_2_54_one(self, resealed: _Resealed) -> None:
        assert (resealed.new.schema_version, resealed.new.canonical_form) == (SCHEMA_VERSION, CANONICAL_FORM)
        assert resealed.new.previous == resealed.old.edition_id

    def test_every_partial_records_the_fingerprint_its_form_2_home_holds(self, resealed: _Resealed) -> None:
        cuts = _cuts(resealed.new)
        assert cuts.keys() == _cuts(resealed.old).keys()
        homes = _homes(resealed.root)
        assert cuts == {urn: homes[urn] for urn in cuts}

    def test_the_catalog_verifies_with_both_forms_live(self, resealed: _Resealed) -> None:
        report = diagnostics.verify_catalog(resealed.root)
        assert report.findings == ()
        assert report.stale == ()
        states = {(e.schema_version, e.state) for e in _full(resealed.root).entries("table-a")}
        assert states == {(_OLD, "live"), (SCHEMA_VERSION, "live")}

    def test_each_form_cites_the_structure_editions_at_its_form(self, resealed: _Resealed) -> None:
        full = _full(resealed.root)
        cited = cited_structures(full, InventoryWriter(resealed.root).artefacts)
        by_schema = {e.edition_id: e.schema_version for p in STRUCTURE_PRODUCTS for e in full.entries(p)}
        assert {by_schema[edition] for _, edition in cited} == {_OLD, SCHEMA_VERSION}


def test_a_data_product_sealed_before_its_structure_products_is_refused_and_seals_after_them(root: Path) -> None:
    with sc.Catalog.create(root, exist_ok=True) as cat:
        wc = cat.product("table-a").working_copy()
        with pytest.raises(sc.SealCheckError, match="seal its structure product again") as caught:
            wc.seal()
        assert {finding.subject for finding in caught.value.findings} == set(_cuts(_manifests(root, "table-a")[_OLD]))
        _seal_structures(cat)
        wc.seal()
    assert _cuts(_manifests(root, "table-a")[SCHEMA_VERSION]) == {
        urn: fingerprint for urn, fingerprint in _homes(root).items() if urn in _cuts(_manifests(root, "table-a")[_OLD])
    }


def test_one_batch_seals_the_structure_products_and_the_data_product(root: Path) -> None:
    with sc.Catalog.create(root, exist_ok=True) as cat:
        outcomes = cat.seal([cat.product(p).working_copy() for p in (*STRUCTURE_PRODUCTS, "table-a")])
    assert outcomes.refused == {}
    assert all(_cuts(_manifests(root, "table-a")[SCHEMA_VERSION]).values())
    assert diagnostics.verify_catalog(root).findings == ()


class TestAWorkingCopyLeftBy023:
    """``table-b``'s unsealed working copy, filled under 0.23.1 with form 1 cuts in ``statcat._meta``."""

    def test_its_seal_records_each_partial_of_at_form_2(self, root: Path) -> None:
        with sc.Catalog.create(root, exist_ok=True) as cat:
            _seal_structures(cat)
            cat.product("table-b").working_copy(resume=True).seal()
        [manifest] = _manifests(root, "table-b").values()
        cuts = _cuts(manifest)
        assert cuts
        assert manifest.canonical_form == CANONICAL_FORM
        homes = _homes(root)
        assert cuts == {urn: homes[urn] for urn in cuts}
        assert diagnostics.verify_catalog(root).findings == ()

    def test_before_the_structure_products_are_sealed_again_it_is_refused(self, root: Path) -> None:
        with sc.Catalog.create(root, exist_ok=True) as cat:
            wc = cat.product("table-b").working_copy(resume=True)
            with pytest.raises(sc.SealCheckError, match="at an earlier canonical form"):
                wc.seal()
            wc.close()
