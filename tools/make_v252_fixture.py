"""Build ``tests/fixtures/v252_catalog.tar.xz``: a catalog whose editions are at sdmxlib store schema 2.52.

Run it with statcatlib 0.22.0, the last release on sdmxlib 0.95 (store schema
2.52), from a directory outside the repository, so the environment cannot
import this checkout's ``src/``:

    cd "$(mktemp -d)"
    env -u VIRTUAL_ENV uv run --no-project --isolated --with "statcatlib[search]==0.22.0" \
        python -I /path/to/statcatlib/tools/make_v252_fixture.py

Every manifest and Inventory entry then records ``"schema_version": "2.52"``.

The catalog holds four products, each with one live edition:

- ``sealed``, a data product: an SDMX dataflow with a coded dimension, a
  binding with two observations, its concepts, a reference-metadata set, and
  a CKAN-shaped dataset with a publisher, spatial coverage and ``en-t-fr``
  text. It is indexed with a deterministic stub encoder under the model name
  ``stub-encoder``, codes and reference metadata included, so its dataset,
  code and concept rows carry vectors and ``text_sha256``.
- ``open``, a data product with one dataset, and an unsealed working copy
  started and indexed under 0.22.
- ``structure-geo``, a structure product holding the codelist ``S:CL_REGION``.
- ``structure-dsd``, a structure product holding a concept scheme and a data
  structure whose dimension takes ``S:CL_REGION``, so its references resolve
  only in ``structure-geo``.

The tests that read it (``tests/test_reseal_252.py``) unpack it into a
temporary directory. It is checked in as an archive: the DuckDB files are
mostly empty pages, and compress to a few tens of kilobytes.
"""

from __future__ import annotations

import hashlib
import math
import shutil
import tarfile
import tempfile
from pathlib import Path

import polars as pl
import sdmxlib as sl

import statcatlib as sc

ARCHIVE = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "v252_catalog.tar.xz"
MODEL_NAME = "stub-encoder"


class StubEncoder:
    """Deterministic 8-dimension unit vectors from the SHA-256 of the text."""

    DIM = 8

    def encode(self, text: str | list[str]) -> list[float] | list[list[float]]:
        """Encode one text or a list of texts."""
        if isinstance(text, list):
            return [self._one(t) for t in text]
        return self._one(text)

    def _one(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode()).digest()
        v = [b / 255.0 + 0.01 for b in digest[: self.DIM]]
        norm = math.sqrt(sum(x * x for x in v))
        return [x / norm for x in v]


def _i(**texts: str) -> sc.InternationalString:
    return sc.InternationalString.of({tag.replace("_", "-"): text for tag, text in texts.items()})


def _rich_dataset() -> sc.OpenDataset:
    """A CKAN-shaped dataset: a publisher, spatial coverage, and ``en-t-fr`` text."""
    return sc.OpenDataset(
        identifier="rain",
        title=_i(en_t_fr="Rainfall totals", fr="Totaux des précipitations"),
        description=_i(en="Monthly rainfall by province", fr="Précipitations mensuelles par province"),
        publisher=sc.Agent(id="STC", name=_i(en="Statistics Canada", fr="Statistique Canada")),
        spatial_coverage=[
            sc.SpatialCoverage(label=_i(en="Ontario", fr="Ontario")),
            sc.SpatialCoverage(uri="https://example.org/region/24", label=_i(fr="Québec")),
        ],
    )


def _concept_ref(scheme: sl.ConceptScheme, concept_id: str) -> sl.Ref[sl.Concept]:
    urn = sl.SdmxUrn.make(
        sl.Concept,
        package="conceptscheme",
        artefact_class="Concept",
        agency=scheme.agency_id,
        id=scheme.id,
        version=scheme.version,
        item_id=concept_id,
    )
    return sl.Ref.of(urn, scheme.concepts[concept_id])


def _sdmx_artefacts() -> tuple[list[object], sl.DataStructure, sl.Dataflow]:
    """A dataflow with a coded dimension, its concepts, and a reference-metadata set."""
    concepts = sl.ConceptScheme(
        id="CS_V3",
        maintainer="V3",
        version="1.0",
        name=_i(en="Concepts"),
        concepts=[
            sl.Concept(id="GEO", name=_i(en="Geography", fr="Géographie"), description=_i(en="Where it was counted")),
            sl.Concept(
                id="RAIN",
                name=_i(en="Rainfall", fr="Précipitations", en_t_fr="Rain amount"),
                description=_i(en="Millimetres of rain in a month"),
            ),
            sl.Concept(id="TOPIC", name=_i(en="Topic")),
        ],
    )
    geo = sl.Codelist(
        id="CL_GEO",
        maintainer="V3",
        version="1.0",
        name=_i(en="Geography"),
        codes=[
            sl.Code(id="ON", name=_i(en="Ontario", fr="Ontario")),
            sl.Code(id="QC", name=_i(en="Quebec", fr="Québec", en_t_fr="Quebec province")),
        ],
    )
    dsd = sl.DataStructure(
        id="DSD_RAIN",
        maintainer="V3",
        version="1.0",
        name=_i(en="Rainfall"),
        dimensions=[sl.Dimension(id="GEO", concept=_concept_ref(concepts, "GEO"), representation=geo)],
    )
    flow = sl.Dataflow(
        id="DF_RAIN",
        maintainer="V3",
        version="1.0",
        name=_i(en="Rainfall by province", fr="Précipitations par province"),
        structure=dsd,
    )
    msd = sl.MetadataStructure(
        id="MSD_V3",
        maintainer="V3",
        version="1.0",
        name=_i(en="Guide"),
        attributes=[
            sl.MetadataAttribute(
                id="TOPIC",
                concept=_concept_ref(concepts, "TOPIC"),
                representation=sl.Facet(type=sl.DataType.XHTML),
            )
        ],
    )
    mdf = sl.Metadataflow(id="MDF_V3", maintainer="V3", version="1.0", name=_i(en="Guide"), structure=msd)
    guide = sl.MetadataSet(
        id="MS_V3",
        maintainer="V3",
        version="1.0",
        structure=mdf,
        name=_i(en="Rainfall guide"),
        targets=[sl.artefact_urn(flow)],
        attributes=[
            sl.ReportedAttribute(
                id="TOPIC",
                value=_i(en="Rainfall is measured at each weather station and summed for the month."),
            )
        ],
    )
    return [concepts, geo, dsd, flow, msd, mdf, guide], dsd, flow


def _structures() -> tuple[sl.Codelist, list[object]]:
    """``S:CL_REGION``, and a concept scheme and data structure that take it."""
    region = sl.Codelist(
        id="CL_REGION",
        maintainer="S",
        version="1.0",
        name=_i(en="Region", fr="Région"),
        codes=[sl.Code(id="E", name=_i(en="East", fr="Est")), sl.Code(id="W", name=_i(en="West", fr="Ouest"))],
    )
    scheme = sl.ConceptScheme(
        id="CS_S",
        maintainer="S",
        version="1.0",
        name=_i(en="Concepts"),
        concepts=[sl.Concept(id="REGION", name=_i(en="Region"))],
    )
    dsd = sl.DataStructure(
        id="DSD_S",
        maintainer="S",
        version="1.0",
        name=_i(en="Regional"),
        dimensions=[sl.Dimension(id="REGION", concept=scheme.ref_to("REGION"), representation=sl.Ref.to(region))],
    )
    return region, [scheme, dsd]


def main() -> None:
    """Write the fixture archive, replacing any earlier one."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "v252_catalog"
        _build(root)
        ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
        with tarfile.open(ARCHIVE, "w:xz", preset=9) as tar:
            tar.add(root, arcname="v252_catalog")
        shutil.rmtree(root)


def _build(root: Path) -> None:
    model = StubEncoder()
    with sc.Catalog.create(root) as cat:
        wc = cat.product("sealed").working_copy(embedding_model=model)
        registry = sl.InMemoryRegistry()
        artefacts, dsd, flow = _sdmx_artefacts()
        registry.add_all(artefacts)
        sc.ingest_sdmx(wc, registry)
        wc.registry.add_all(artefacts[4:])
        wc.registry.write_observations(schema="obs", table="df_rain", source=pl.DataFrame({"GEO": ["ON", "QC"]}))
        wc.registry.add(sl.DataflowBinding.from_dsd(dsd, dataflow=sl.Ref.to(flow), schema="obs", table="df_rain"))
        wc.put(_rich_dataset())
        wc.build_index(embedding_model=model, model_name=MODEL_NAME, embed_codes=True, include_reference_metadata=True)
        wc.seal()

        wc = cat.product("open").working_copy(embedding_model=model)
        wc.put(sc.OpenDataset(identifier="snow", title=_i(en="Snowfall", fr="Neige"), description=_i(en="Snowfall")))
        wc.build_index(embedding_model=model, model_name=MODEL_NAME)
        wc.seal()

        wc = cat.product("open").working_copy(embedding_model=model)
        wc.put(sc.OpenDataset(identifier="hail", title=_i(en="Hailfall", fr="Grêle"), description=_i(en="Hailfall")))
        wc.build_index(embedding_model=model, model_name=MODEL_NAME)
        wc.close()

        region, rest = _structures()
        wc = cat.product("structure-geo").working_copy(kind="structure")
        wc.registry.add_all([region])
        wc.seal()
        wc = cat.product("structure-dsd").working_copy(kind="structure")
        wc.registry.add_all(rest)
        wc.seal()


if __name__ == "__main__":
    main()
