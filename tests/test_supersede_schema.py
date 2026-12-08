"""`CatalogAdmin.supersede_schema`: the end of a store schema rollout (GH-182, sharded catalog spec §9.2 step 5).

The synthetic catalogs record leaves with `sdmxlib.inventory.record` and
`InventoryWriter.try_commit`, so they need no sealed edition: the change
reads no manifest. `TestTheV252Catalog` re-seals a product of the catalog
statcatlib 0.22 sealed at 2.52 (`tools/make_v252_fixture.py`) and supersedes
its 2.52 entry, as an operator ends the 0.23.0 rollout.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, tzinfo
from pathlib import Path

import pytest
from sdmxlib.inventory import FullInventory, Kind, Leaf, local_fetch, record
from sdmxlib.storage.schema import SCHEMA_VERSION
from typer.testing import CliRunner

import statcatlib as sc
from statcatlib.admin import CatalogAdmin, SupersedeReport
from statcatlib.cli import app
from statcatlib.store.inventory import InventoryWriter
from tests.conftest import unpack_v252

pytestmark = pytest.mark.integration

_OLD = "2.52"
_EARLIER = datetime(2026, 11, 10, 8, 0, tzinfo=UTC)


def _id(n: int) -> str:
    return f"01a18e00-0000-7000-8000-{n:012d}"


def _record(leaf: Leaf | None, product: str, n: int, schema: str, *, kind: Kind = "data") -> Leaf:
    """*leaf* with edition *n* recorded live at *schema*, built on the product's newest edition."""
    previous = None if leaf is None else leaf.editions[-1].edition_id
    return record(
        leaf,
        product_id=product,
        kind=kind,
        lifecycle="revisable",
        edition_id=_id(n),
        previous=previous,
        manifest_sha256="0" * 64,
        schema_version=schema,
        embargo=False,
        now=_EARLIER,
    )


def _catalog(root: Path) -> Path:
    """A catalog in the middle of a rollout from 2.52.

    ``both`` and ``geo`` (a structure product) are live at 2.52 and at this
    schema, ``old`` only at 2.52, and ``new`` only at this schema.
    """
    sc.Catalog.create(root).close()
    leaves = {
        "both": _record(_record(None, "both", 1, _OLD), "both", 2, SCHEMA_VERSION),
        "geo": _record(_record(None, "geo", 3, _OLD, kind="structure"), "geo", 4, SCHEMA_VERSION, kind="structure"),
        "old": _record(None, "old", 5, _OLD),
        "new": _record(None, "new", 6, SCHEMA_VERSION),
    }
    InventoryWriter(root).try_commit(None, leaves, now=_EARLIER, kind="seal", reason="the rollout's seals")
    return root


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return _catalog(tmp_path / "cat")


def _head(root: Path) -> FullInventory:
    return FullInventory(local_fetch(root)).refresh()


def _states(root: Path) -> dict[str, tuple[str, str]]:
    """Each entry's schema and state, by ``<product>/<edition_id>``."""
    return {
        f"{product}/{e.edition_id}": (e.schema_version, e.state)
        for product, leaf in _head(root).leaves().items()
        for e in leaf.editions
    }


class TestSupersede:
    def test_each_old_entry_is_superseded_and_the_new_heads_stay_live(self, root: Path) -> None:
        report = CatalogAdmin.open(root).supersede_schema(_OLD, reason="jdoe: end the 2.52 rollout", dry_run=False)

        assert report.superseded == (f"both/{_id(1)}", f"geo/{_id(3)}")
        assert _states(root) == {
            f"both/{_id(1)}": (_OLD, "superseded"),
            f"both/{_id(2)}": (SCHEMA_VERSION, "live"),
            f"geo/{_id(3)}": (_OLD, "superseded"),
            f"geo/{_id(4)}": (SCHEMA_VERSION, "live"),
            f"old/{_id(5)}": (_OLD, "live"),
            f"new/{_id(6)}": (SCHEMA_VERSION, "live"),
        }

    def test_a_product_live_only_at_the_old_schema_is_refused_and_the_rest_written(self, root: Path) -> None:
        report = CatalogAdmin.open(root).supersede_schema(_OLD, reason="jdoe: end the 2.52 rollout", dry_run=False)

        assert list(report.refused) == [f"old/{_id(5)}"]
        assert "only live edition" in report.refused[f"old/{_id(5)}"]
        assert report.seq == 2
        assert _states(root)[f"both/{_id(1)}"] == (_OLD, "superseded")

    def test_one_release_version_records_the_reason(self, root: Path) -> None:
        report = CatalogAdmin.open(root).supersede_schema(_OLD, reason="jdoe: end the 2.52 rollout", dry_run=False)

        head = _head(root).root
        assert (head.seq, head.event.kind, head.event.reason) == (report.seq, "release", "jdoe: end the 2.52 rollout")
        assert isinstance(head.changes, tuple)
        assert sorted(c.product_id for c in head.changes) == ["both", "geo"]

    def test_a_dry_run_reports_the_same_and_writes_nothing(self, root: Path) -> None:
        admin = CatalogAdmin.open(root)
        before = _states(root)

        dry = admin.supersede_schema(_OLD, reason="jdoe: plan")

        assert dry == SupersedeReport(_OLD, (f"both/{_id(1)}", f"geo/{_id(3)}"), dry.refused, dry_run=True, seq=None)
        assert list(dry.refused) == [f"old/{_id(5)}"]
        assert (_head(root).root.seq, _states(root)) == (1, before)
        real = admin.supersede_schema(_OLD, reason="jdoe: end it", dry_run=False)
        assert (real.superseded, real.refused) == (dry.superseded, dry.refused)

    def test_a_second_run_supersedes_nothing_and_writes_nothing(self, root: Path) -> None:
        admin = CatalogAdmin.open(root)
        admin.supersede_schema(_OLD, reason="jdoe: end it", dry_run=False)

        again = admin.supersede_schema(_OLD, reason="jdoe: again", dry_run=False)

        assert (again.superseded, list(again.refused), again.seq) == ((), [f"old/{_id(5)}"], None)
        assert _head(root).root.seq == 2

    def test_the_current_schema_is_refused(self, root: Path) -> None:
        with pytest.raises(ValueError, match="this sdmxlib's store schema"):
            CatalogAdmin.open(root).supersede_schema(SCHEMA_VERSION, reason="jdoe", dry_run=False)
        assert _head(root).root.seq == 1

    @pytest.mark.parametrize("dry_run", [True, False])
    def test_a_blank_reason_is_refused(self, root: Path, *, dry_run: bool) -> None:
        with pytest.raises(ValueError, match="needs a reason"):
            CatalogAdmin.open(root).supersede_schema(_OLD, reason=" ", dry_run=dry_run)

    def test_a_catalog_with_no_version_supersedes_nothing(self, tmp_path: Path) -> None:
        sc.Catalog.create(tmp_path / "empty").close()

        report = CatalogAdmin.open(tmp_path / "empty").supersede_schema(_OLD, reason="jdoe", dry_run=False)

        assert report == SupersedeReport(_OLD, (), {}, dry_run=False, seq=None)

    def test_a_lost_race_plans_again_against_the_new_head(self, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        admin = CatalogAdmin.open(root)
        writer = admin._writer
        original = writer.try_commit
        calls: list[int] = []

        def raced(*args: object, **kwargs: object) -> object:
            if not calls:
                calls.append(1)
                # Another writer records "old" at this schema first, so it is no longer refused.
                head = writer.head()
                leaf = _record(_head(root).leaf("old"), "old", 7, SCHEMA_VERSION)
                original(head, {"old": leaf}, now=_EARLIER, kind="seal", reason="a late seal")
            return original(*args, **kwargs)  # pyrefly: ignore[bad-argument-type]

        monkeypatch.setattr(writer, "try_commit", raced)

        report = admin.supersede_schema(_OLD, reason="jdoe: end it", dry_run=False)

        assert report.superseded == (f"both/{_id(1)}", f"geo/{_id(3)}", f"old/{_id(5)}")
        assert (report.refused, report.seq) == ({}, 3)


def _invoke(*args: str) -> tuple[int, str]:
    result = CliRunner().invoke(app, ["admin", "supersede-schema", *args])
    return result.exit_code, result.output


class TestTheCommand:
    def test_it_writes_the_rest_prints_each_refusal_and_exits_1(self, root: Path) -> None:
        code, output = _invoke(str(root), _OLD, "--reason", "jdoe: end the 2.52 rollout")

        assert code == 1, output
        assert f"supersede both/{_id(1)}" in output
        assert f"supersede geo/{_id(3)}" in output
        assert f"REFUSED old/{_id(5)}: " in output
        assert "Inventory version 2 written: superseded 2 live edition(s) at schema 2.52, refused 1." in output
        assert _states(root)[f"both/{_id(1)}"] == (_OLD, "superseded")

    def test_it_exits_0_when_nothing_is_refused(self, tmp_path: Path) -> None:
        root = tmp_path / "cat"
        sc.Catalog.create(root).close()
        leaf = _record(_record(None, "both", 1, _OLD), "both", 2, SCHEMA_VERSION)
        InventoryWriter(root).try_commit(None, {"both": leaf}, now=_EARLIER, kind="seal", reason="seal")

        code, output = _invoke(str(root), _OLD, "--reason", "jdoe: end the 2.52 rollout")

        assert code == 0, output
        assert "Inventory version 2 written: superseded 1 live edition(s) at schema 2.52, refused 0." in output

    def test_a_dry_run_prints_the_plan_and_writes_nothing(self, root: Path) -> None:
        code, output = _invoke(str(root), _OLD, "--reason", "jdoe: plan", "--dry-run")

        assert code == 1, output
        assert f"supersede both/{_id(1)}" in output
        assert "This dry run changed nothing." in output
        assert _head(root).root.seq == 1

    def test_nothing_to_supersede_writes_nothing(self, root: Path) -> None:
        code, output = _invoke(str(root), "2.40", "--reason", "jdoe")

        assert code == 0, output
        assert "No live edition at schema 2.40 was superseded; nothing was written." in output
        assert _head(root).root.seq == 1

    def test_the_current_schema_exits_1(self, root: Path) -> None:
        code, output = _invoke(str(root), SCHEMA_VERSION, "--reason", "jdoe")

        assert code == 1, output
        assert "ERROR supersede_schema ends a rollout" in output
        assert _head(root).root.seq == 1

    @pytest.mark.parametrize("args", [(), ("--reason", " ")])
    def test_a_missing_or_blank_reason_exits_2(self, root: Path, args: tuple[str, ...]) -> None:
        code, _ = _invoke(str(root), _OLD, *args)

        assert code == 2
        assert _head(root).root.seq == 1


class _Ahead:
    """Stands in for `datetime` in `statcatlib.admin`, whose prune calls only ``datetime.now(UTC)``."""

    def __init__(self, ahead: timedelta) -> None:
        self.ahead = ahead

    def now(self, tz: tzinfo | None = None) -> datetime:
        return datetime.now(tz) + self.ahead


class TestTheV252Catalog:
    """``sealed`` re-sealed at this schema, then its 2.52 entry superseded and, after the window, retired."""

    def test_the_old_entry_is_superseded_then_retired_and_the_new_head_serves(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        pytest.importorskip("lancedb", reason="the re-seal rebuilds the search index")
        root = unpack_v252(tmp_path)
        admin = CatalogAdmin.open(root)
        [old] = [e.edition_id for e in admin.editions("sealed")]
        with sc.Catalog.create(root, exist_ok=True) as cat:
            new = cat.product("sealed").working_copy().seal().edition_id

        report = admin.supersede_schema(_OLD, reason="jdoe: end the 2.52 rollout", dry_run=False)

        assert report.superseded == (f"sealed/{old}",)
        assert sorted(report.refused) == sorted(
            f"{p}/{admin.editions(p)[0].edition_id}" for p in ("open", "structure-dsd", "structure-geo")
        )
        assert {e.edition_id: e.state for e in admin.editions("sealed")} == {old: "superseded", new: "live"}
        with sc.Catalog.open(root) as cat:
            assert [d.identifier for d in cat.product("sealed").view().query(sc.OpenDataset).all()] == ["rain"]

        monkeypatch.setattr("statcatlib.admin.datetime", _Ahead(timedelta(days=31)))
        pruned = admin.prune(older_than=timedelta(days=30), reason="jdoe: retire", dry_run=False)

        assert pruned.retired == (f"sealed/{old}",)
        assert [e.edition_id for e in admin.editions("sealed")] == [new]
