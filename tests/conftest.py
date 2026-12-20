"""Shared fixtures for statcatlib tests."""

from __future__ import annotations

import contextlib
import shutil
import tarfile
import tempfile
import weakref
from collections.abc import Generator, Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any

import polars as pl
import pytest
import sdmxlib as sl
from sdmxlib import InternationalString, Ref
from sdmxlib.edition import Producer
from sdmxlib.edition import seal as seal_edition
from sdmxlib.model.concept import Concept
from sdmxlib.model.urn import SdmxUrn

import statcatlib as sc
from tests._http_mock import HttpMock, install

if TYPE_CHECKING:
    import duckdb
    import lancedb.table

    from statcatlib.store.lance import LanceIndex


def untyped(value: object) -> Any:
    """Erase a value's static type on the way to a runtime guard.

    Some tests exist to prove that passing the wrong type *fails* — that a
    `ClassVar` cannot be assigned, that `put()` rejects a non-string. A type
    checker is right to object to those call sites, so the intent is stated
    here once rather than as a suppression at each of them.
    """
    return value


class ScratchStore(sc.WorkingCopy, sc.EditionView):
    """A working copy that also answers its view's queries: one object, as 0.11's ``Catalog`` was.

    For the tests that write and read through one name (``store.put(...)``
    then ``store.query(...)``), so they stay as they were. It is a
    `WorkingCopy`, so ingest accepts it, and its reads are its own view's,
    which sees every write at once. Built from a working copy by
    `scratch_store`; it reaches private state on purpose.
    """

    @classmethod
    def _from(cls, wc: sc.WorkingCopy) -> ScratchStore:
        scratch = object.__new__(cls)
        scratch.__dict__.update(wc.__dict__)
        return scratch


#: Every `ScratchStore` opened, so `_close_scratch_stores` can close those a test leaves open.
_OPENED: list[ScratchStore] = []


@pytest.fixture(autouse=True)
def _close_scratch_stores() -> Iterator[None]:
    """Close the scratch stores a test opened and left open, when it ends.

    Each holds a DuckDB database, and each database its own thread pool, so
    stores left to the garbage collector exhaust the process's threads over a
    full run. Stores a module-scoped fixture opened are opened before this
    fixture starts, and stay open for the module.
    """
    start = len(_OPENED)
    yield
    for scratch in _OPENED[start:]:
        scratch.close()
    del _OPENED[start:]


@pytest.fixture
def http_mock(monkeypatch: pytest.MonkeyPatch) -> Iterator[HttpMock]:
    """Answer the test's `httpx2` requests from registered responses, and fail on one left unanswered or unused."""
    mock = install(monkeypatch)
    yield mock
    mock.check()


def open_scratch(path: Path | None = None, product: str = "p", **options: Any) -> ScratchStore:
    """A `ScratchStore` over a new catalog at *path*, or in a temporary directory.

    The temporary directory is deleted when the store is garbage collected.
    *options* go to `Product.working_copy`.
    """
    owned = path is None
    root = Path(tempfile.mkdtemp(prefix="statcat-test-")) / "catalog" if path is None else path
    cat = sc.Catalog.create(root, exist_ok=True)
    scratch = ScratchStore._from(cat.product(product).working_copy(**options))
    _OPENED.append(scratch)
    weakref.finalize(scratch, cat.close)
    if owned:
        weakref.finalize(scratch, shutil.rmtree, root.parent, ignore_errors=True)
    return scratch


@contextlib.contextmanager
def scratch_store(path: Path | None = None, product: str = "p", **options: Any) -> Generator[ScratchStore]:
    """`open_scratch` as a context manager, which closes the working copy at the end."""
    scratch = open_scratch(path, product, **options)
    try:
        yield scratch
    finally:
        scratch.close()


def seal_and_view(store: sc.WorkingCopy) -> sc.EditionView:
    """Seal *store* and return a view of the edition it became, through a catalog opened read-only."""
    root = store._writer.root
    edition = store.seal()
    cat = sc.Catalog.open(root)
    view = cat.product(edition.product_id).view()
    weakref.finalize(view, cat.close)
    return view


def cursor_of(store: sc.EditionView) -> duckdb.DuckDBPyConnection:
    """The store's cursor on its edition, for raw SQL in a test (private on purpose)."""
    return store._cursor()


def require_index(store: sc.EditionView) -> LanceIndex:
    """The view's search index, narrowed from ``LanceIndex | None``.

    The store's ``_lance`` is `None` until an index is built, and a test that
    reaches for it has already built one. Narrowing here rather than with an
    `assert` at each of the call sites keeps the reason in one place — and
    gives a failure that names the cause instead of an `AttributeError` on
    `None`.
    """
    index = store._store._lance
    assert index is not None, "store has no search index — call build_index() first"
    return index


def search_table(store: sc.EditionView, lang: str = "en") -> lancedb.table.Table:
    """One language's Lance table, straight from a store.

    `require_index` then `require_table`; both narrowings are failed
    assumptions for a test that has already built an index.
    """
    return require_table(require_index(store), lang)


def require_table(index: LanceIndex, lang: str = "en") -> lancedb.table.Table:
    """One language's Lance table, narrowed from ``Table | None``.

    `LanceIndex.table_for` returns `None` for a language with no table, which
    for a test is a failed assumption rather than a branch to handle.
    """
    table = index.table_for(lang)
    assert table is not None, f"no search table for {lang!r}"
    return table


def concept_of(component_id: str) -> Ref[Concept]:
    """A concept identity for a fixture's DSD component or MSD attribute.

    sdmxlib 0.68 refuses a component without one as it is built. The
    reference is left unresolved and its scheme is never stored, so
    `sdmx.concept` holds no row for it and a dimension's name still falls
    back to its id, as it did before a concept was required.
    """
    urn = SdmxUrn.make(
        Concept,
        package="conceptscheme",
        artefact_class="Concept",
        agency="TEST",
        id="CS_TEST",
        version="1.0",
        item_id=component_id,
    )
    return Ref[Concept].unresolved(urn)


def _i(en: str) -> InternationalString:
    return InternationalString(en=en)


def _theme(name: str) -> sc.ConceptRef:
    """Build a ConceptRef for a test theme using a synthetic URI."""
    slug = name.lower().replace(" ", "_")
    return sc.ConceptRef(uri=f"urn:test:theme:{slug}", label=_i(name))


def _ds(
    identifier: str,
    title: str,
    description: str,
    publisher: str,
    theme_ids: list[str] | None = None,
    frequency: str | None = None,
    status: str | None = None,
) -> sc.OpenDataset:
    return sc.OpenDataset(
        identifier=identifier,
        title=_i(title),
        description=_i(description),
        publisher=sc.Agent(name=_i(publisher), id=publisher),
        themes=[_theme(t) for t in (theme_ids or [])],
        frequency=sc.Frequency(id=frequency) if frequency else None,
        status=status,
    )


def _stat_ds(
    identifier: str,
    title: str,
    description: str,
    publisher: str,
    theme_ids: list[str] | None = None,
    frequency: str | None = None,
    status: str | None = None,
    num_series: int | None = None,
) -> sc.AggregateDataset:
    return sc.AggregateDataset(
        identifier=identifier,
        title=_i(title),
        description=_i(description),
        publisher=sc.Agent(name=_i(publisher), id=publisher),
        themes=[_theme(t) for t in (theme_ids or [])],
        frequency=sc.Frequency(id=frequency) if frequency else None,
        status=status,
        num_series=num_series,
    )


#: Declared as `sc.Dataset`, the union of the concrete kinds, because that is
#: what `put()` accepts. `list[sc.BaseDataset]` was wrong the moment the
#: signature narrowed: every object here is concrete, but the
#: annotation promised a base class `put()` does not take.
FIXTURE_DATASETS: list[sc.Dataset] = [
    _stat_ds(
        "EXR",
        "Exchange Rate EUR/USD",
        "Daily exchange rates published by ECB",
        "ECB",
        ["Economy", "Finance"],
        "DAILY",
        "current",
        5,
    ),
    _stat_ds("M1", "Money Supply M1", "Monthly money supply aggregates", "ECB", ["Economy"], "MONTHLY", "current", 12),
    _stat_ds(
        "UNEMP",
        "Unemployment Rate",
        "Quarterly unemployment by member state",
        "ESTAT",
        ["Labour"],
        "QUARTERLY",
        "current",
        80,
    ),
    _stat_ds(
        "GDP",
        "GDP Growth",
        "Annual GDP growth rate for EU member states",
        "ESTAT",
        ["Economy"],
        "ANNUAL",
        "current",
        30,
    ),
    _ds("CO2", "CO2 Emissions", "Annual CO2 emissions by country", "OECD", ["Environment"], "ANNUAL", "current"),
    _ds(
        "LFS",
        "Labour Force Survey",
        "Monthly labour force participation survey",
        "StatCan",
        ["Labour"],
        "MONTHLY",
        "current",
    ),
    _stat_ds("BOND", "Bond Yields", "Daily government bond yields", "ECB", ["Finance"], "DAILY", "current", 20),
    _ds("TRADE", "Trade Balance", "Quarterly trade balance statistics", "OECD", ["Economy"], "QUARTERLY", "current"),
    _ds(
        "ENERGY",
        "Energy Consumption",
        "Annual energy consumption by sector",
        "ESTAT",
        ["Environment"],
        "ANNUAL",
        "current",
    ),
    _stat_ds(
        "GDP_PROV",
        "GDP by Province",
        "Quarterly GDP broken down by Canadian province",
        "StatCan",
        ["Economy"],
        "QUARTERLY",
        "current",
        13,
    ),
    _ds("LEND", "Bank Lending Rates", "Monthly bank lending rates", "ECB", ["Finance"], "MONTHLY", "archived"),
    _stat_ds(
        "EMP_SEC",
        "Employment by Sector",
        "Monthly employment statistics by economic sector",
        "ESTAT",
        ["Labour"],
        "MONTHLY",
        "archived",
        50,
    ),
]


@pytest.fixture(scope="module")
def indexed_store(tmp_path_factory: pytest.TempPathFactory) -> Iterator[sc.EditionView]:
    """The fixture datasets, sealed, as a view of the sealed edition: the seal builds the BM25 index.

    Module-scoped: the seal's index build is the expensive part, and the
    tests only read.
    """
    pytest.importorskip("lancedb", reason="search needs statcatlib[search]")
    path = tmp_path_factory.mktemp("indexed") / "catalog"
    with sc.Catalog.create(path) as catalog:
        wc = catalog.product("p").working_copy()
        wc.put(FIXTURE_DATASETS)
        wc.seal()
        catalog.refresh()
        yield catalog.product("p").view()


@pytest.fixture
def catalog(tmp_path: Path) -> Iterator[sc.Catalog]:
    """A writable catalog, created empty in the test's temporary directory."""
    with sc.Catalog.create(tmp_path / "catalog") as cat:
        yield cat


@pytest.fixture
def wc(catalog: sc.Catalog) -> Iterator[sc.WorkingCopy]:
    """A working copy of product ``p`` in `catalog`, closed at the end of the test."""
    working_copy = catalog.product("p").working_copy()
    yield working_copy
    working_copy.close()


@pytest.fixture
def view(wc: sc.WorkingCopy) -> sc.EditionView:
    """`wc`'s view, taken once: it sees later writes, since it shares the working copy's store."""
    return wc.view()


@pytest.fixture
def sealed_view(catalog: sc.Catalog, wc: sc.WorkingCopy) -> sc.EditionView:
    """The fixture datasets, sealed from `wc`, as ``catalog.product("p").view()``."""
    wc.put(FIXTURE_DATASETS)
    wc.seal()
    catalog.refresh()
    return catalog.product("p").view()


@pytest.fixture
def store(tmp_path: Path) -> Iterator[ScratchStore]:
    """The fixture datasets in a `ScratchStore`: a working copy that also answers its view's queries."""
    with scratch_store(tmp_path / "catalog") as s:
        s.put(FIXTURE_DATASETS)
        yield s


# -- structure products (Phase 3) ----------------------------------------------

#: A geography codelist of three codes in two levels, the hierarchy built on it,
#: an industry classification, and a concept scheme whose coded concepts name
#: the two codelists: the three structure products of design CUJ 1, in small.
GEO = sl.Codelist(
    id="CL_GEO",
    maintainer="T",
    version="1.0",
    name={"en": "geography"},
    codes=[
        sl.Code(id="CA", name={"en": "Canada"}),
        sl.Code(id="ON", name={"en": "Ontario"}, parent_id="CA"),
        sl.Code(id="QC", name={"en": "Quebec"}, parent_id="CA"),
    ],
)
GEO_HIERARCHY = sl.Hierarchy(
    id="HCL_GEO",
    maintainer="T",
    version="1.0",
    name={"en": "geography hierarchy"},
    tree=[
        sl.HierarchicalCode(
            id="CA",
            code=GEO.ref_to("CA"),
            children=[
                sl.HierarchicalCode(id="ON", code=GEO.ref_to("ON")),
                sl.HierarchicalCode(id="QC", code=GEO.ref_to("QC")),
            ],
        )
    ],
)
NAICS = sl.Codelist(
    id="CL_NAICS",
    maintainer="T",
    version="1.0",
    name={"en": "industries"},
    codes=[sl.Code(id="11", name={"en": "Agriculture"}), sl.Code(id="21", name={"en": "Mining"})],
)
CONCEPTS = sl.ConceptScheme(
    id="CS_CODR",
    maintainer="T",
    version="1.0",
    name={"en": "concepts"},
    concepts=[
        sl.Concept(id="GEO", name={"en": "geography"}, core_representation=sl.Ref.to(GEO)),
        sl.Concept(id="INDUSTRY", name={"en": "industry"}, core_representation=sl.Ref.to(NAICS)),
        sl.Concept(id="OBS_VALUE", name={"en": "value"}),
    ],
)
GEO_DSD = sl.DataStructure(
    id="DSD_GEO",
    maintainer="T",
    version="1.0",
    name={"en": "by geography"},
    dimensions=[sl.Dimension(id="GEO", concept=CONCEPTS.ref_to("GEO"), local_representation=sl.Ref.to(GEO))],
    measures=[sl.Measure(id="OBS_VALUE", concept=CONCEPTS.ref_to("OBS_VALUE"))],
)
GEO_FLOW = sl.Dataflow(id="DF_GEO", maintainer="T", version="1.0", name={"en": "by geography"}, structure=GEO_DSD)


def structure_source(root: Path) -> sl.EditionRegistry:
    """A sealed edition standing for an FMR's structures, open read-only; the caller closes it.

    It holds `GEO`, `GEO_HIERARCHY`, `NAICS`, `CONCEPTS`, `GEO_DSD` and `GEO_FLOW`.
    """
    root.mkdir(parents=True)
    with sl.LocalRegistry.build(root) as builder:
        builder.add_all([GEO, GEO_HIERARCHY, NAICS, CONCEPTS, GEO_DSD, GEO_FLOW])
        edition_dir = builder.edition_dir
    seal_edition(edition_dir, product_id="source", producer=Producer(name="tests", version="1"))
    return sl.LocalRegistry.edition(edition_dir)


#: A catalog statcatlib 0.22.0 sealed at sdmxlib store schema 2.52 (`tools/make_v252_fixture.py`).
V252_ARCHIVE = Path(__file__).parent / "fixtures" / "v252_catalog.tar.xz"


def unpack_v252(where: Path) -> Path:
    """Unpack `V252_ARCHIVE` into *where*; the catalog directory."""
    with tarfile.open(V252_ARCHIVE) as tar:
        tar.extractall(where, filter="data")
    return where / "v252_catalog"


#: A CODR catalog statcatlib 0.23.1 sealed at store schema 2.54, canonical form 1 (`tools/make_v254_fixture.py`).
V254_ARCHIVE = Path(__file__).parent / "fixtures" / "v254_catalog.tar.xz"


def unpack_v254(where: Path) -> Path:
    """Unpack `V254_ARCHIVE` into *where*; the catalog directory."""
    with tarfile.open(V254_ARCHIVE) as tar:
        tar.extractall(where, filter="data")
    return where / "v254_catalog"


def sealed_data_edition(root: Path, *, product_id: str = "p") -> Path:
    """A data edition with one binding, one Parquet file and a search index, sealed in a catalog at *root*."""
    codelist = sl.Codelist(
        id="CL_FREQ", maintainer="T", version="1.0", name={"en": "frequency"}, codes=[sl.Code(id="A", name={"en": "A"})]
    )
    scheme = sl.ConceptScheme(
        id="CS_F", maintainer="T", version="1.0", name={"en": "c"}, concepts=[sl.Concept(id="FREQ", name={"en": "f"})]
    )
    dsd = sl.DataStructure(
        id="DSD_F",
        maintainer="T",
        version="1.0",
        name={"en": "d"},
        dimensions=[sl.Dimension(id="FREQ", concept=scheme.ref_to("FREQ"), local_representation=sl.Ref.to(codelist))],
    )
    flow = sl.Dataflow(id="DF_F", maintainer="T", version="1.0", name={"en": "f"}, structure=dsd)
    with sc.Catalog.create(root, exist_ok=True) as cat:
        wc = cat.product(product_id).working_copy()
        wc.registry.add_all([scheme, codelist, dsd, flow])
        wc.registry.write_observations(schema="obs", table="df_f", source=pl.DataFrame({"FREQ": ["A"]}))
        wc.registry.add(sl.DataflowBinding.from_dsd(dsd, dataflow=Ref.to(flow), schema="obs", table="df_f"))
        wc.put(
            sc.OpenDataset(
                identifier="d1", title=InternationalString(en="One"), description=InternationalString(en="One")
            )
        )
        edition = wc.seal()
    return root / "products" / product_id / edition.edition_id


def sealed_referring_edition(root: Path) -> Path:
    """A structure edition, sealed in a catalog at *root*, whose references resolve only in two other products.

    Its `CONCEPTS` scheme names `GEO` and `NAICS`, which the catalog's other
    structure products hold, so `check_edition` given no ``structures=`` finds
    each one unresolved.
    """
    source = structure_source(root.parent / f"{root.name}-source")
    with source, sc.Catalog.create(root, exist_ok=True) as cat:
        geo = cat.product("structure-geo").working_copy(kind="structure")
        geo.fill_structures(source, families=[sl.Codelist, sl.Hierarchy], agency="T", ids=["CL_GEO", "HCL_*"])
        geo.seal()
        classifications = cat.product("structure-classifications").working_copy(kind="structure")
        classifications.fill_structures(source, artefacts=[NAICS.urn])
        classifications.seal()
        concepts = cat.product("structure-concepts").working_copy(kind="structure")
        concepts.fill_structures(source, families=[sl.ConceptScheme])
        edition = concepts.seal()
    return root / "products" / "structure-concepts" / edition.edition_id
