# Changelog

All notable changes to this project will be documented in this file.

## [0.29.0] - 2026-12-29

### Breaking Changes

statcatlib requires `sdmxlib>=0.108.0,<0.109`, so an install that holds
sdmxlib 0.107 upgrades it with statcatlib. The store schema stays 2.55 and the
canonical form stays `"2"`, so an edition sealed with sdmxlib 0.100.1 or later
opens as it is, no product is sealed again and no search index is rebuilt. The
manifest format, the Inventory format, the `statcat` schema, the `statcat`
section format and search index format 4 do not change. sdmxlib 0.108 has no
breaking change: it changes `FmrRegistry.submit` and `sdmxlib.migration`, which
statcatlib does not call. The
[upgrading guide](https://statcat-suite.github.io/statcatlib/upgrading/#0290-sdmxlib-01080)
names both changes.

- **deps**: Require sdmxlib>=0.108.0,<0.109 (GH-207)

## [0.28.0] - 2026-12-29

### Breaking Changes

statcatlib requires `sdmxlib>=0.107.0,<0.108`, so an install that holds
sdmxlib 0.106 upgrades it with statcatlib. The store schema stays 2.55 and the
canonical form stays `"2"`, so an edition sealed with sdmxlib 0.100.1 or later
opens as it is, no product is sealed again and no search index is rebuilt. The
manifest format, the Inventory format, the `statcat` schema, the `statcat`
section format and search index format 4 do not change. sdmxlib 0.107 breaks
`sdmxlib.migration`, which statcatlib does not import: `plan(..., held=)` on
`Target.fmr` asks a new question, `fmr.held-version`, and `Plan.apply` raises
until it is answered. The
[upgrading guide](https://statcat-suite.github.io/statcatlib/upgrading/#0280-sdmxlib-01070)
links sdmxlib's guide for code that plans a migration.

- **deps**: Require sdmxlib>=0.107.0,<0.108 (GH-204)

## [0.27.0] - 2026-12-24

### Breaking Changes

statcatlib requires `sdmxlib>=0.106.0,<0.107`, so an install that holds
sdmxlib 0.105 upgrades it with statcatlib. The store schema stays 2.55 and the
canonical form stays `"2"`, so an edition sealed with sdmxlib 0.100.1 or later
opens as it is, no product is sealed again and no search index is rebuilt. The
manifest format, the Inventory format, the `statcat` schema, the `statcat`
section format and search index format 4 do not change. sdmxlib 0.106 breaks
`sdmxlib.migration`, which statcatlib does not call: a plan for `Target.fmr`
and `Applied.expected_for` count an agency as declared only when `held=` says
so. The
[upgrading guide](https://statcat-suite.github.io/statcatlib/upgrading/#0270-sdmxlib-01060)
links sdmxlib's guide for code that calls them.

- **deps**: Require sdmxlib>=0.106.0,<0.107 (GH-201)

## [0.26.0] - 2026-12-24

### Breaking Changes

statcatlib requires `sdmxlib>=0.105.0,<0.106`, so an install that holds
sdmxlib 0.100 upgrades it with statcatlib. The store schema stays 2.55 and the
canonical form stays `"2"`, so an edition sealed with sdmxlib 0.100.3 opens as
it is and no product is sealed again. The manifest format, the Inventory
format, the `statcat` schema, the `statcat` section format and search index
format 4 do not change. sdmxlib 0.102, 0.103 and 0.104 break
`sdmxlib.migration` and `FmrRegistry.submit`, which statcatlib does not call.
The
[upgrading guide](https://statcat-suite.github.io/statcatlib/upgrading/#0260-sdmxlib-01050)
links sdmxlib's guide for code that calls them.

- **deps**: Require sdmxlib>=0.105.0,<0.106 (GH-198)

## [0.25.0] - 2026-12-20

### Breaking Changes

- **deps**: Require httpx2 in place of httpx

### Bug Fixes

- **search**: Probe the embedding dimension with get_embedding_dimension

### Documentation

- Build the site with Zensical
- Describe the canonical_form in each leaf entry

### Features

- **inventory**: Record the manifest's canonical_form in every leaf entry
- **cross-product**: Read an entry's canonical form from its canonical_form

### Miscellaneous

- **deps**: Ruff 0.17.8 and mkdocs-material 9.8.3
- **deps**: Pyrefly 1.5.3

## [0.24.0] - 2026-12-20

### Breaking Changes

- **deps**: Require sdmxlib>=0.100.1,<0.101 and store schema 2.55 (GH-185)

### Bug Fixes

- **release**: Skip the final rule across canonical forms (GH-185)
- **cross-product**: Compare fingerprints at one canonical form only (GH-185)
- **seal**: Recompute partial_of for partials cut at canonical form 1 (GH-185)

### Documentation

- Describe the upgrade to sdmxlib 0.100.1, store schema 2.55 and canonical form 2 (GH-185)

## [0.23.1] - 2026-12-08

statcatlib requires `sdmxlib>=0.96.2,<0.97`. `CatalogAdmin.supersede_schema`
and `statcat admin supersede-schema` move each product's live entry at an old
store schema to `superseded` in one Inventory version, which ends the 2.52
rollout. The `statcat` schema, the section format, the search index format and
the Inventory format do not change. The
[upgrading guide](https://statcat-suite.github.io/statcatlib/upgrading/#0231-sdmxlib-0962-and-the-supersede-of-an-old-store-schema)
gives the command.

### Documentation

- Describe the supersede that ends the 2.52 rollout (GH-182)

### Features

- **admin**: Supersede the live entries at an old store schema (GH-182)

### Testing

- **admin**: Cover the supersede of an old store schema (GH-182)

## [0.23.0] - 2026-12-08

### Breaking Changes

statcatlib requires `sdmxlib>=0.96.1,<0.97`. sdmxlib 0.96 moves the store
schema from 2.52 to 2.54, so every product is sealed again from its 2.52
edition; sdmxlib 0.96.1 upgrades a copy of the 2.52 store in place, so the
seal needs no sources. This release reads only editions sealed at 2.54 and
refuses a search index of format 3 with `IncompatibleCatalogError`. The
`statcat` schema, the `statcat` section format and search index format 4 do
not change. The
[upgrading guide](https://statcat-suite.github.io/statcatlib/upgrading/#0230-sdmxlib-0961-every-edition-sealed-again-from-its-252-edition-and-search-index-format-3-refused)
gives the re-seal loop and the upgrade order.

- **deps**: Require sdmxlib>=0.96.1,<0.97
- **search**: Refuse search index format 3

### Bug Fixes

- **release**: Check structure editions at this store schema only

### Documentation

- Describe the upgrade to sdmxlib 0.96 and store schema 2.54
- Describe the re-seal of a 2.52 edition without its sources

### Features

- **store**: Start a working copy from a product's live 2.52 edition

### Testing

- Take the store schema version from sdmxlib.storage.schema
- Remove the search index format 3 fixture and its tests
- Cover a product whose editions were sealed at store schema 2.52
- Add a catalog statcatlib 0.22 sealed at store schema 2.52

## [0.22.0] - 2026-12-05

statcatlib requires `sdmxlib>=0.95,<0.96`. sdmxlib 0.95 keeps the store
schema at 2.52, and the `statcat` schema, section format and search index
format do not change, so no catalog is rebuilt or re-indexed.

### Bug Fixes

- **blob**: Redact the SAS signature from httpx's request log (GH-171)
- **cli**: Report SAS signing from the store, and document each command's SAS permissions (GH-171)

### Features

- **cli**: Sign with a container SAS as an explicit, refusable unsafe opt-in (GH-171)

### Miscellaneous

- **deps**: Require sdmxlib 0.95
- **deps**: Pyrefly 1.5.2, pydoclint 0.12, ruff 0.17.6 and uv_build 0.13.13

### Testing

- Run the test tiers in parallel with pytest-xdist (GH-166)
- **stores**: Seal the 200-table mix and upload it in parallel

## [0.21.0] - 2026-11-18

### Breaking Changes

Every label, filter and search call takes a required, keyword-only `lang`,
labels return `sdmxlib.LocalisedString`, and the seal writes search index
format 4 (GH-91). This release reads version 3 and 4 indexes, and search over
a version 3 index raises `IncompatibleCatalogError` until the product is
re-indexed. No catalog is re-ingested. The
[upgrading guide](https://statcat-suite.github.io/statcatlib/upgrading/#0210-labels-carry-their-language-and-search-index-format-4)
gives the upgrade order, the re-index loop and the call table.

- **scopes**: Return LocalisedString from codelist and scheme labels
- **store**: Return Labels from the view's label maps; key spatial facets by URI or hash
- **query**: Require lang and take tag tuples in projections and filters
- **search**: Require lang in search and tag every hit with its stored language
- **search**: Index each row under the tags its stored text holds
- **search**: Write search index format 4 with language pairs

### Bug Fixes

- **search**: Name index tables from the tag and count region-tag tables in check_catalog
- **sdmx**: Drop empty names at SDMX ingest

### Documentation

- **design**: Add the label lookup design for GH-91 and language-tags slice 4
- **design**: Add the EGM review of the label lookup design
- **design**: Revise the label lookup design after review
- **design**: Add the second EGM review of the label lookup design
- **design**: Revise the label lookup design after the second review
- **design**: Add the LocalisedString audit table
- Describe label lookup, gaps and search index format 4
- Give the working way to encode Labels and a LocalisedString
- Pass lang in the docstring examples of the search and label calls

### Features

- **labels**: Add Langs, Gap, Labels, RowList, ValueList and the label errors

### Testing

- Enumerate every lang parameter and pin tag_alias
- Cover agent_labels, concept_labels gaps and unknown entity filter keys
- Rebuild the version 3 fixture with statcatlib 0.20.0 and cover every scope over it

## [0.20.0] - 2026-11-18

### Breaking Changes

- **deps**: Require sdmxlib>=0.89,<0.90. No statcatlib call changes and no catalog
  is rebuilt. Code that calls sdmxlib directly meets sdmxlib 0.89's change to the
  availability builders' time dimension (StatCat-Suite/sdmxlib#392). The
  [upgrading guide](https://statcat-suite.github.io/statcatlib/upgrading/#0200-sdmxlib-089-and-the-seal-keeps-the-index-build_index-built)
  describes both.

### Bug Fixes

- **seal**: Keep the index options of build-index across processes (GH-108).
  `build_index` records its options in `statcat._meta.index_options`. A seal with
  no row changed since `build_index` keeps the index without encoding any text
  again, in the same process or a later one. When a row changed, a seal in a later
  process rebuilds the index with the recorded options and the encoder passed to
  `working_copy(embedding_model=)`; before, it rebuilt with the default options.

## [0.19.0] - 2026-11-13

### Documentation

- **design**: Add the Inventory history stage 2 design (GH-125)
- **design**: Add the EGM review of the Inventory history stage 2 design (GH-125)
- **design**: Revise the Inventory history stage 2 design after review (GH-125)
- Describe statcat admin create and CatalogAdmin.create (GH-159)
- **design**: Record the owner's answers to the stage 2 questions (GH-125)

### Features

- **admin**: Add CatalogAdmin.create for a catalog in object storage (GH-159)
- **cli**: Add statcat admin create (GH-159)

## [0.18.0] - 2026-11-12

### Documentation

- **design**: Record the A1 check and the filled leaf read in the release job design
- Describe the release job, its refusal record and its runbook (GH-52)
- **design**: State the release job as built (GH-52)

### Features

- **access**: Add the release job's access precondition (GH-52)
- **release**: Add the release job: fold, release and retire (GH-52)
- **cli**: Add statcat release (GH-52)

### Testing

- **stores**: Run the release job against Azurite (GH-52)

## [0.17.0] - 2026-11-12

### Breaking Changes

- **admin**: Run CatalogAdmin over a blob catalog, with statcat admin and advance-current (GH-52)
- **deps**: Require sdmxlib>=0.88,<0.89 (GH-52)
- **store**: Write the product's lifecycle into the statcat section and add fold_lifecycle; catalog_section requires the lifecycle keyword (GH-52)

### Bug Fixes

- **tests**: Sign the stores tier's HEAD with SharedKey (GH-136)
- **tests**: Remove Azurite's anonymous volume when the tier stops (GH-136)

### Documentation

- **design**: Add the EGM review of the Phase 5 release job design (GH-52)
- **design**: Add the Phase 5 release job and garbage collection design (GH-52)
- **design**: Record the owner's decisions on the Phase 5 questions (GH-52)
- Describe leaf artefact records and the section's lifecycle (GH-52, GH-125)
- Describe the GC job, its deletion log and runbook (GH-52)
- Describe EmbargoReader for the preview and pre-materialisation (GH-52)

### Features

- **store**: Record artefact records in every leaf entry and read them from leaves (GH-52, GH-125)
- **jobs**: Add the jobs configuration (GH-52)
- **store**: Add Change.now, a None change, advance_current, retire_change and _ObjectOps.list (GH-52)
- **gc**: Add statcat gc and collect_garbage, the GC job (GH-52)
- **embargo**: Add EmbargoReader, the reader of embargoed editions (GH-52)

### Testing

- Expect sdmxlib 0.88's refusal of an unsafe manifest path (GH-52)

## [0.16.2] - 2026-11-07

### Bug Fixes

- **upload**: Exit 2 when obstore cannot build the store from the environment (GH-146)

### Testing

- **upload**: Check AZURE_ALLOW_HTTP alone keeps every request on https (GH-146)
- **upload**: Send the AZURE_ALLOW_HTTP test's store through an explicit proxy_url (GH-146)

## [0.16.1] - 2026-11-07

### Bug Fixes

- **upload**: Refuse obstore's emulator, Fabric, skip-signature and encryption-key variables in any spelling (GH-134)

### Documentation

- **design**: Record the owner's choice of concurrent leaf reads
- **blob**: Add a credential-precedence item to the real-account checklist (GH-134)
- **blob**: Limit checklist item 10 to what an offline run leaves open (GH-134)
- **design**: Record the obstore variable decisions in D7 and the concurrent leaf read (GH-134)
- **upgrading**: List the obstore variables statcat upload refuses in 0.16.1 (GH-134)

## [0.16.0] - 2026-11-06

### Breaking Changes

- **deps**: Require sdmxlib>=0.87,<0.88 (GH-140)
- **store**: Call a custom InventoryStorage.read from worker threads through sdmxlib 0.87's reader; its read must be safe to call from several threads (GH-140)

### Documentation

- **upgrading**: State that a custom InventoryStorage read runs on worker threads (GH-140)
- **blob**: Measure the reader's own pool in checklist item 9 (GH-140)

## [0.15.0] - 2026-11-06

### Breaking Changes

- **deps**: Require sdmxlib>=0.86,<0.87
- **catalog**: Raise ValueError from Catalog.open with a URI string, where it raised FileNotFoundError (GH-98)

### Bug Fixes

- **upload**: Refuse token and endpoint overrides; check the store in AzureBlobRest
- **catalog**: Name the cached directory in a blob view's manifest error (GH-98)

### Documentation

- **design**: Add the Phase 4 catalog on blob storage design
- **design**: Revise the Phase 4 blob storage design with the owner's decisions
- **design**: Revise the Phase 4 design for the review and the owner's decisions
- **design**: Add the EGM review reports for the Phase 4 design
- **design**: Name the fold's receive check in the Phase 4 design
- **design**: Apply the second review round to the Phase 4 design
- **design**: Mark S2, S3 and S7 resolved in the Phase 4 design
- **design**: List the Phase 4 design at revision 4 in the sitemap
- Describe the blob Inventory writer and the blob extra (GH-98)
- Describe statcat upload and the pending/ document (GH-98)
- **blob**: Describe reading a remote catalog and the embargo boundary (GH-98)
- **catalog**: State a blob view's remedy and its secrets refusal (GH-98)
- Describe inventory_corpus and the Inventory read bench (GH-98)
- **bench**: Record the Inventory read at 7,000 products (GH-98)
- **blob**: Add a 64-thread leaf read to the real-account checklist

### Features

- **store**: Add the InventoryStorage seam and the blob Inventory writer (GH-98)
- **store**: Add the digest read and a check for an install with no lancedb (GH-98)
- **upload**: Add upload_edition and statcat upload (GH-98)
- **blob**: Add pull_edition and the reader's cache checks (GH-98)
- **catalog**: Open a catalog in object storage with BlobLocation (GH-98)
- **testing**: Add inventory_corpus, an Inventory of documents alone (GH-98)
- **bench**: Add the Inventory read measurement over Azurite (GH-98)

### Refactoring

- **store**: Load the blob extra with function-level imports (GH-98)

### Testing

- **stores**: Add the stores tier over Azurite to just ci (GH-98)
- **upload**: Cover the upload, the digest read and the command (GH-98)
- **catalog**: Cover remote catalogs over MemoryStore and Azurite (GH-98)
- **testing**: Check the change list inventory_corpus records (GH-98)

## [0.14.0] - 2026-11-04

### Breaking Changes

- **deps**: Require sdmxlib>=0.85,<0.86 (GH-125)
- **store**: Write the history fields in every root and refuse what stage 1 cannot write (GH-125)
- **store**: Record the routing fields of every edition (GH-98)

### Documentation

- **bench**: Record the Phase 4 corpus measurements of the no-home comparison (GH-124)
- Describe the history fields and InventoryWriteRefusedError (GH-125)
- Describe the routing fields a recorded entry carries (GH-98)

### Features

- **testing**: Add the CODR corpus generator and the Phase 4 bench script (GH-124)
- **diagnostics**: Check each entry's routing fields in verify-catalog (GH-98)

### Testing

- **store**: Run sdmxlib's history conformance against the writer (GH-125)
- **store**: Cover the routing fields through seals, repairs and verify-catalog (GH-98)

## [0.13.0] - 2026-11-03

Phase 3: structure products and partial codelists in data products. `docs/upgrading.md`'s 0.13.0 section describes the changes; no catalog is rebuilt.

### Documentation

- **design**: Draft the Phase 3 design for structure products and partials (GH-51)
- **design**: Resolve the EGM review of the Phase 3 design (GH-51)
- **design**: Record the owner's answers to the Phase 3 design's open questions (GH-51)
- Describe structure products and the publish check (GH-51)
- Describe partials in data products and the CODR generator (GH-51)
- **design**: Follow the amended spec items 4, 7 and 8 (GH-51)
- Describe the cross-product rules and stale data editions (GH-51)
- **design**: Record Phase 3 slice S4 as built (GH-51)

### Features

- **store**: Add structure products, fill_structures and the publish check at seal (GH-51)
- **store**: Fill data products with partials and check them at seal (GH-51)
- **testing**: Add the CODR generator (GH-51)
- **store**: Enforce the cross-product rules at seal and record (GH-51)
  - A seal, batch, release, rollback or journal repair that breaks spec §6.5 item 4, 7 or 8 raises `CrossProductRuleError` and writes nothing.
- **diagnostics**: Report stale data editions and keep their structure editions (GH-51)
- **doctor**: Report stale live data editions as info (GH-51)
- **doctor**: Warn about partials with no structure home (GH-51)
  - `statcat doctor` reports a stale live data edition as `info` and a stale embargoed one as `warning`, and warns under `partials with no structure home` about a partial whose URN no structure edition holds full.

### Performance

- **seal**: Skip the fingerprint recompute in the seal's publish check (GH-51)
  - The seal passes `fingerprints=False` to `check_edition`; the journal repair and `verify-catalog` still recompute.

### Testing

- Cover partials in data products and the CODR generator (GH-51)
- Cover the cross-product rules, stale editions and the prune guard (GH-51)

### Miscellaneous

- **deps**: Require `sdmxlib>=0.84,<0.85` (GH-51).

## [0.12.1] - 2026-11-02

### Refactoring

- **store**: Create Inventory files with sdmxlib's create_exclusive (GH-115)
  - A directory fsync that fails now raises after the file is created, where statcatlib's own helper ignored
    the error. Mounts without fsync on a directory are tracked in StatCat-Suite/sdmxlib#343.
- **catalog**: Check the manifest digest in LocalRegistry.edition (GH-115)
  - `Product.view` reads `manifest.json` once; a missing, malformed or mismatched manifest still raises `IncompatibleCatalogError`.

### Miscellaneous

- **deps**: Require `sdmxlib>=0.82.0,<0.83` (GH-115).

## [0.12.0] - 2026-11-02

A catalog is now a directory of products, each a chain of immutable editions,
with an Inventory that records which edition of each product is live.
`Catalog`, `Product`, `WorkingCopy` and `EditionView` replace the single
`Catalog` store, `CatalogAdmin` changes what is live, and `statcat
verify-catalog`, `statcat doctor` and `statcat prune` check, report on and
trim a catalog. statcatlib now requires sdmxlib `>=0.81.0,<0.82`.

**Upgrading:** statcatlib 0.12 refuses every 0.11 catalog and 0.72 bundle,
and there is no migrator: rebuild each catalog by re-ingesting it. Serve a
0.12 catalog with sdmxlib-rest 0.9.0 or later. The
[upgrading guide](https://statcat-suite.github.io/statcatlib/upgrading/)
maps every removed name to its replacement.

### Breaking Changes

- **catalog**: Replace `Catalog` with `Catalog`, `Product`, `WorkingCopy` and
  `EditionView`; a working copy is written and sealed into an edition, and
  `Catalog.open` is read-only (GH-102)
- Adopt sdmxlib 0.80 and delete the bundle API and the data-path code
  (GH-101); require sdmxlib 0.81 (GH-104)
- Stop using English as an identifier: a publisher or creator needs an id,
  and contact ids change (GH-94)
- **ckan**: Keep every language tag and drop invented English (GH-84)

### Features

- **catalog**: Write the Inventory, and seal one product or several in one
  Inventory version (GH-102, GH-103)
- **admin**: Add `CatalogAdmin` with `rollback`, `release`, `cancel`,
  `set_embargo`, `describe` and `prune`, and `Catalog.description`
  (GH-104, GH-105)
- **cli**: Add `statcat verify-catalog`, `statcat doctor` and `statcat prune`
  (GH-105)
- **search**: Reuse a carried vector whose text hash matches, when
  `build_index` is given `model_name` (GH-103)
- **cli**: Add `statcat build-index --lifecycle` (GH-102)

### Bug Fixes

- **search**: Record the annotation fingerprint for an edition with no rows
  (GH-105)
- **search**: Name the carried embedding model when a seal re-encodes
  (GH-102)
- **store**: Check the statcat schema before DDL on a resumed first edition
  (GH-102)
- **search**: Drop orphaned language tables in `build_index` and report them
  in `check_catalog` (GH-41)
- **store**: Refuse a catalog whose statcat schema is another version (GH-39)
- **search**: Refuse a search index whose manifest version this build does
  not read (GH-40)
- **store**: Leave no unfinished result on the shared connection (GH-43)
- **query**: Add `lang` to `QueryBuilder.search` and `hybrid_search` (GH-60)
- **query**: Rank only filtered datasets in `QueryBuilder` search (GH-59)
- **query**: Validate `distribution()` and `has_service()` keys (GH-71)
- **store**: Bind every value in bulk bridge inserts (GH-89)
- **ckan**: Store `geographic_region` codes as concept identifiers (GH-83)
- **search**: Drop GitLab issue numbers from three warnings (GH-28)

### Documentation

- Add the upgrading guide, the catalog format specification
  (`catalog-format.md`), and pages for `CatalogAdmin`, the tools and how
  search works.
- Add the RFCs for products, editions and the Inventory and for language
  tags, and the Phase 2a design (GH-96).
- Adopt the suite site block, generate the API reference (GH-56), add EGM
  contracts for the package tree, and drop issue references and history
  from docstrings and comments (GH-28).

### Miscellaneous

- **lint**: Turn off SLF001 suite-wide (GH-67)

## [0.11.0] - 2026-10-23

Fixes `ingest_data`, whose observations could not be read back. Up to 0.10.1
it stored the pivoted frame, one column per code of the measure dimension,
while the `DataflowBinding` it registered describes the long layout, a column
per dimension and measure. Reading the dataflow through
`store.registry.obs(flow)` raised a DuckDB `BinderException`.

From 0.11.0 `ingest_data` stores the long layout, one row per observation, and
the binding reads it:

```python
obs = store.registry.obs(sl.Dataflow.parse_urn(ds.sdmx_dataflow_urn))
obs.filter(obs.col("GEO") == "CA").frame()   # long
obs.pivot(on=ds.measure_dim)                  # wide
```

`measure_dim` no longer changes what is stored. It must name one of the DSD's
dimensions, and it is recorded as `AggregateDataset.measure_dim`, the axis to
pass to `pivot(on=...)`. `ingest_data` now raises `ValueError` when the
dataflow's DSD is not stored, where it used to write a table with no binding.

**Upgrading:** re-run `ingest_data` for each dataflow in an existing catalog.
That rewrites its `lake.<agency>.df_<id>_<version>` table in the long layout,
which the binding can read. SQL that read the wide columns directly must pivot
instead. The sdmxlib store schema is unchanged, so nothing else needs a
rebuild.

The docs described a Parquet file attached as a `Distribution` and read with
`pl.scan_parquet`, and a `cat.observations()` method that does not exist. They
now describe the DuckLake table and `store.registry.obs(flow)`. A docs pass
also corrected the catalog folder layout (`meta.duckdb`, `lake.ducklake`,
`parquet/`), the `Hit` objects `search()` returns, and `QueryBuilder`
immutability.

### Breaking Changes

- **sources**: `ingest_data` stores the long layout its binding reads (GH-29)

### Documentation

- Rewrite user docs and CLAUDE.md to the writing-style rules; gate prose (GH-28)

### Miscellaneous

- **types**: Pyrefly is the only type checker; cap the checkers (GH-7)
- **docs**: Port the docstring gate tool from sdmxlib; lint tools/ (GH-9)

## [0.10.1] - 2026-10-23

Fixes folder catalogs created from a relative path, such as
`Catalog("my_catalog")`. Up to 0.10.0 such a catalog recorded its parquet
location relative to the working directory. From any other directory it
opened and answered counts and facets, then failed on the first query that
read observations. `Catalog(path)` also refused a catalog opened by a
different spelling of its path, relative versus absolute.

From 0.10.1 a new catalog records an absolute path, and `Catalog(path)` opens
any catalog by any spelling of its path. An older relative one reads
correctly from any directory. **Open it read-write once to repair it:** that
rewrites the recorded path to absolute, which readers that use it exactly as
written, such as `data_path=Embedded()`, need. A read-only open leaves it as
it is. Catalogs created from an absolute path need nothing. The store schema
is unchanged (2.48), so 0.10.0 catalogs open without a rebuild.

### Bug Fixes

- **store**: Open a folder catalog by any spelling of its path (GH-23)

### Miscellaneous

- Align the release tooling and CLAUDE.md with the suite baseline (GH-10, GH-11, GH-17)

### Testing

- Strict pytest, warnings as errors, and coverage with a floor (GH-8)

## [0.10.0] — 2026-10-23

Moves to sdmxlib 0.72, which owns the bundle manifest
(`bundle.manifest.json`, sdmxlib GH-56). sdmxlib 0.72 keeps store schema
2.48, so catalogs built by 0.9.x open without a rebuild.

**Publish a bundle with `statcatlib.bundle.publish_bundle`, after
`build_index()`.** It writes sdmxlib's manifest with a `statcat` section,
and `check_bundle` / `statcat bundle check` checks the bundle against it.
The manifest lists every file with its sha256, so anything written
afterwards fails the check, including `statcat bundle rebind`: check before
rebinding. **A builder that writes its own `bundle.manifest.json` now has
its bundle refused by sdmxlib's `LocalRegistry.bundle`, and so by
sdmxlib-rest.** Republish it with `publish_bundle`. statcatlib's own
`open_bundle` does not read the manifest.

**Run `build_index()` once on an existing catalog before publishing it.**
The index now records a fingerprint of the annotations it was built from
(`statcat:searchExclude`, `statcat:searchContext`, `skos:altLabel`).
`check_bundle` reports an index built without one. When an overlay folded
into the store changes those annotations, `Catalog.open()` warns, and keeps
warning until the index is rebuilt. Nothing rebuilds it automatically.

Searching a catalog no longer rewrites its search index: the first query in
each process used to rebuild it, so serving workers re-indexed on startup.

### Bug Fixes

- Ship the actual Apache-2.0 licence text
- **search:** Reuse a built FTS index instead of rebuilding it on the first query

### Documentation

- **bundle:** Publishing and checking a bundle

### Features

- **search:** Detect a stale index when overlays change its annotations (GH-3)
- **testing:** `synthetic_catalog` builds published statcat bundles of any shape (GH-3)
- **bundle:** `publish_bundle`, `check_bundle` and `statcat bundle check` (GH-3)

### Dependencies

- Require sdmxlib 0.72.0 for its bundle manifest and checker

## [0.9.1] — 2026-10-22

`ingest_data()` can fetch observations from Eurostat, which 0.9.0
listed as a known issue. sdmxlib 0.70.1 keeps store schema 2.48, so
catalogs built by 0.9.0 open without a rebuild.

### Bug Fixes

- **deps:** Require sdmxlib 0.70.1 so ingest_data fetches from Eurostat

## [0.9.0] — 2026-10-22

Moves to sdmxlib 0.70, which needs **Python 3.14** and **DuckDB 2.0**.

**Catalogs and bundles built by 0.8.0 must be rebuilt.** sdmxlib's store
schema went from 2.19 to 2.48, and sdmxlib migrates by dropping its `sdmx`
schema. Opened read-write, a 0.8.0 catalog would have lost every artefact
its datasets link to, with no error. `Catalog.open()` now refuses such a
catalog with `IncompatibleCatalogError` and leaves it untouched. A catalog
written under DuckDB 2 cannot be opened by 0.8.0, so deploy this release
before building any bundle with it.

`ingest_data()` cannot fetch observations from Eurostat yet: sdmxlib's
`RestRegistry.obs()` sends an `Accept` header Eurostat refuses (sdmxlib
GH-50). Structure ingest from Eurostat is unaffected.

### Bug Fixes

- **sources:** Ingest_data reads observations through reg.obs()

### Documentation

- README and CLAUDE.md for sdmxlib 0.70

### Features

- **store:** Refuse to open a catalog whose sdmx schema sdmxlib would drop (**breaking**)

### chore

- **deps:** Require sdmxlib 0.70, DuckDB 2 and Python 3.14 (**breaking**)

## [0.8.0] — 2026-10-22

First release as **statcatlib**, formerly `pinaxlib` (imported as `pinax`),
renamed to stop colliding with the Django project of that name. The version
line restarts at 0.x on purpose: the old 1.0–7.x numbering claimed an API
stability the project never had. Until 1.0, a minor release may break the
API. Every entry below this one is a pinaxlib release, and its `#N`
references are issues in the archived GitLab project.

Catalogs and bundles built by pinaxlib must be rebuilt, and code updated:

| pinaxlib                   | statcatlib                   |
| -------------------------- | ---------------------------- |
| `import pinax as pk`       | `import statcatlib as sc`    |
| `pinax` CLI                | `statcat` CLI                |
| DuckDB schema `pinax`      | DuckDB schema `statcat`      |
| `pinax:searchContext`      | `statcat:searchContext`      |
| `pinax:searchExclude`      | `statcat:searchExclude`      |
| `PINAX_EMBED_BATCH_SIZE`   | `STATCAT_EMBED_BATCH_SIZE`   |

### Bug Fixes

- **deps:** Cap duckdb below 2

### Documentation

- Bring the reference up to the current API

### Refactoring

- Rename pinax to statcatlib, and make GitHub its home (**breaking**)

## [7.2.0] — 2026-10-19

### Features

- **search:** Pinax:searchExclude keeps annotated codes out of the code corpus

## [7.1.1] — 2026-10-08

### Bug Fixes

- **deps:** Support sdmxlib 0.67
- **bundle:** Honour an explicit data_path over the lake stamp (#126)

## [7.1.0] — 2026-10-02

### Bug Fixes

- **search:** Accept deliberate NULL embeddings on lancedb >= 0.39 (#125)

## [7.0.0] — 2026-08-27

### Documentation

- **bundle:** Align tables and lift callouts into admonitions

### Features

- **bundle:** Layout-aware data_path policies for open_bundle (#120) (**breaking**)

## [6.1.0] — 2026-08-27

### Bug Fixes

- **search:** Warn when an asymmetric encoder's prefixes are missing (#81)

### Features

- **bundle:** Trust the lake's embedded data_path (#98)
- **ci:** Type-check tests/ with both checkers (#116)

## [6.0.0] — 2026-08-26

### Bug Fixes

- **tests:** Correct the tmp_path annotation, drop 28 suppressions
- **model:** Extras is string-to-string, and says so (#114) (**breaking**)
- **model:** Kind is a ClassVar on each variant, not a field on the base (**breaking**)
- **store:** Guards that return, a tagged edge, and 32 dead conversions (#107)
- **scopes:** An SDMX edge reports an unsupported reduction legibly (#109)

### Documentation

- Name the real gate, and why a pipeline must never block a merge
- Docstrings that agree with their signatures (#108)
- Google docstring sections, and the args they were hiding (#105)
- Plain backticks, not Sphinx roles (#105)
- Bring the prose to sdmxlib 0.61

### Features

- **query:** Descent resolves through q.hierarchy_applicability (**breaking**)

### Performance

- **query:** Join the descendant set, do not scan it (**breaking**)

### Refactoring

- **store:** One checked spec per entity, not five parallel tables
- **store:** One source for the dataset column order (**breaking**)
- Remove the StatCan coupling, and the dead API names it hid (**breaking**)
- **store:** Name the search union, check the reconstructor table (#109)
- **lance:** Name the two libraries and the manifest (#109)
- **store:** The encoder contract, stated so a real encoder meets it (#109)
- **store:** The search corpus has a shape, so declare it (#109)
- **store:** A Protocol for the encoder, a TypedDict for the sidecar (#109)
- **query:** Recover the types Any was erasing (#109)
- Type the two shells properly (#109)
- Object over Any in the small files (#109)
- **store:** Row values are object, not Any (**breaking**)
- The compile context is attrs, like everything around it
- **store:** Sl.Registry is sl.LocalRegistry
- **scopes:** Meet ItemList's SupportsId bound
- **query:** Pinax owns its compile context

## [5.24.0] — 2026-08-18

### Bug Fixes

- **search:** Build IVF_FLAT so vector search stops quantising away the answer

### Documentation

- Document per-language search indexes

### Features

- **search:** Warn once when a search index is out of date

### Refactoring

- **search:** Gate the ANN build on vectors, not rows

## [5.23.0] — 2026-08-14

### Features

- **search:** Warn when serving a pre-#101 search index
- **search:** Commit index rebuilds atomically via a manifest
- **search:** Give each language its own FTS index and table

### Refactoring

- **search:** Declare the Lance table schema explicitly

## [5.22.1] — 2026-08-14

### Bug Fixes

- **search:** Select reference-metadata blend text per language

### Documentation

- Refresh stale API references in CLAUDE.md

## [5.22.0] — 2026-08-14

### Features

- **search:** Fold language-tagged altLabels per language

## [5.21.0] — 2026-07-07

### Features

- **search:** Down-convert XHTML reference-metadata to markdown at index time

## [5.20.0] — 2026-07-07

### Features

- **search:** Reference metadata as a first-class entity kind + query API

## [5.19.0] — 2026-06-30

### Features

- **search:** Punctuation-insensitive name/text matching

## [5.18.0] — 2026-06-30

### Features

- **search:** Accent-insensitive name/text matching across FTS and substring filters

## [5.17.0] — 2026-06-29

### Features

- **cli:** Expose reference-metadata blends via --reference-metadata-blend
- **store:** Fold pinax:searchContext annotations into per-language code corpus

## [5.16.1] — 2026-06-11

### Performance

- **deps:** Bump sdmxlib to >=0.35 for batched ingest writes

## [5.16.0] — 2026-06-10

### Features

- **cli:** Expose CodelistIndexPolicy via --codelist-policy flag

## [5.15.0] — 2026-06-10

### Features

- **store:** Typed search scopes + FTS-only codelist policy + concept indexing

## [5.14.0] — 2026-06-10

### Features

- **bundle:** Portable lake.ducklake via open-time data_path normalization

## [5.13.0] — 2026-06-09

### Features

- **query:** Migrate to sdmxlib 0.33 + add q.within (#93)

## [5.12.1] — 2026-06-03

### Bug Fixes

- **store:** Use per-thread DuckDB cursors for thread safety
- **search:** Build ANN index on embedding column

## [5.12.0] — 2026-06-02

### Bug Fixes

- **cli:** Drop resolve_path=True on build-index BUNDLE arg

### Features

- **store:** Read_only=True for multi-worker Catalog opens
- **store:** Catalog.data_path + azure_credentials kwargs

## [5.11.0] — 2026-05-12

### Features

- **store:** Code-search extensions for catalog-specific tuning

## [5.10.1] — 2026-05-11

### Bug Fixes

- **cli:** Force multi-command mode so `pinax build-index` parses correctly

## [5.10.0] — 2026-05-11

### Features

- **cli:** Add pinax build-index command and richer embeddings sidecar

## [5.9.0] — 2026-05-11

### Features

- **bundle:** DuckLake data plane via meta.duckdb + lake sidecar

## [5.8.1] — 2026-05-10

### Documentation

- **catalog:** Update for bundle architecture; add registry tests

## [5.8.0] — 2026-05-10

### Refactoring

- **catalog:** Bundle on-disk layout — bundle.duckdb + parquet/
- **catalog:** Compose sl.Registry as a property (Decision 7)
- **query:** Compile filters via sl.CompileContext
- **schema:** Rename _pinax schema → pinax (parallel with sdmx)
- **catalog:** Path-style construction, drop create/open/open_or_create
- Rename CatalogStore → Catalog, free pk.Catalog for the store

## [5.6.0] — 2026-04-28

### Bug Fixes

- **store:** Bump sdmxlib to v0.14.1 and fix spatial_labels FR query

### Features

- **store:** Public attach_embedding_model() for opened catalogs

## [5.5.0] — 2026-04-27

### Bug Fixes

- **search:** Preserve exact matches when fuzzy matching is enabled
- **search:** Improve search quality and API ergonomics

### Features

- **search:** Code-level BM25 search and opt-in code embeddings

## [5.4.0] — 2026-04-26

### Bug Fixes

- **store:** Persist creator field, uniform terminal methods, internal cleanup

### Features

- **search:** Add code-level search indexing

## [5.3.0] — 2026-04-24

### Documentation

- Document fuzzy search parameter
- Update all docs for v5.2.0 features

### Features

- **search:** Add fuzzy parameter to BM25 full-text search

## [5.2.0] — 2026-04-20

### Features

- **store:** Row typed projection — .select() returns Row not dict
- **scopes:** Batch_labels() on CodelistScope and CodelistsScope
- **query:** Lazy graph traversal — upstream/downstream/related return QueryBuilder
- **query:** NotLoadedError and UNLOADED sentinel for selective loading

### Refactoring

- **query:** Make .collect() the canonical terminal, .all() the alias

## [5.1.0] — 2026-04-20

### Features

- **query:** Add QueryBuilder.include() for selective relationship loading

## [5.0.0] — 2026-04-20

### Documentation

- Update all docs for SKOS, unified put(), and removed codes= param

### Features

- SKOS concept schemes as first-class artefacts (#72) (**breaking**)

## [4.0.0] — 2026-04-18

### Bug Fixes

- **search:** Use MatchQuery for proper BM25 AND/OR and default to OR

### Features

- DatasetScope API, batch hydration, empty IN() fix (#70, #71) (**breaking**)
- **search:** Configurable BM25 query strategy with AND default (#68)
- **store:** Ranked projections and semantic search scores (#65, #66)

## [3.5.0] — 2026-04-17

### Bug Fixes

- **store:** Call _init_lance() in _open_folder() so .open() enables search
- **store:** Catch ImportError from LanceIndex.__init__
- **store:** Make bulk_load() re-entrant to support nesting
- **store:** Use plain CHECKPOINT instead of FORCE CHECKPOINT
- **store:** Resolve bulk ingest deadlock, cursor leak, and per-row indexing

### Features

- **sources:** Expose prepare_sdmx() for single-put ingest with caller enrichment

### Performance

- **store:** Remove pointless LanceDB index rebuild from bulk_load() exit
- **store:** Pass embedding vectors to LanceDB without list conversion
- **store:** Bulk SQL for text collection, progress callback for build_index
- **store:** Batch INSERT for keywords and spatial bridge tables

## [3.4.0] — 2026-04-17

### Features

- **store:** Add public transaction() context manager

## [3.3.0] — 2026-04-17

### Bug Fixes

- **schema:** Rename catalog schema to _pinax to avoid DuckDB name collision

### Features

- **store:** Expose public store.cursor property with search_path set

## [3.2.0] — 2026-04-17

### Documentation

- Document .select(), .scalars(), .exists() and enriched scope labels

### Features

- **query:** Add .select(), .scalars() projection modifiers and .exists() terminal

## [3.1.0] — 2026-04-17

### Documentation

- Update documentation for v3.1 search & discovery features

### Features

- **search:** Enrich index with theme/dimension labels, add batch encoding (#50)
- **query:** Add MAP column filters — has_spatial, has_keyword, title_contains, description_contains (#51, #47)
- **query:** Support sort_by() on MAP columns like title (#46)
- **scopes:** Generalize enrich system to codelists, add CodelistsScope

## [3.0.0] — 2026-04-16

### Features

- V3 redesign — relational schema, MAP columns, LanceDB search (**breaking**)
- **statcan:** Add UOM label support and bulk code index insert

### Refactoring

- Remove StatCan connector, add bulk_load() and bulk bridge INSERTs

## [2.1.0] — 2026-04-15

### Features

- Add pk.urn helpers for building SDMX URN strings

## [2.0.0] — 2026-04-15

### Bug Fixes

- **store:** Add codelist_urn to dataset_codes table (#45)
- Silence git-cliff warnings for merge commits
- **store:** Key publisher facet and filter by agent ID instead of name
- **store:** Populate dataset_dimensions bridge table on write
- **store:** Persist French columns in contacts, licences, spatial, distributions
- **statcan:** Handle plain-string values in bilingual freq dict
- Handle plain string freq values in _parse_ndm_freq

### Documentation

- Add AI assistance disclaimer to README
- Add Pinakes etymology to README
- Add llms.txt for LLM context sharing
- **model:** Document ds.kind as the preferred type discrimination mechanism
- **statcan:** Add semantic and hybrid search tutorial
- **api:** Document build_index and fix vector extra install instructions

### Features

- Add lazy scope-based graph traversal API with pk.each() expressions (**breaking**)
- **store:** Add "spatial" and "type" to the facet vocabulary
- **store:** Multi-field sort and NULLS LAST in QueryBuilder.sort_by()
- **store:** Expose per-item relevance scores in SearchResult
- **store:** Add theme_labels() and spatial_labels() convenience methods
- **store:** Add QueryBuilder.from_ids() to seed queries from ID lists
- **store:** Add defer_fts() context manager to batch FTS rebuilds
- **statcan:** Make ndm_record_to_dataset public; batch publications with put_all
- **search:** Add statcan-embeddings just recipe and semantic search docs
- **search:** Hybrid semantic search via LanceDB (issue #27)

### Performance

- Use NDM API max page size of 500 (was defaulting to 10)

### Refactoring

- **store:** Make themes schema scheme-aware
- Rename package from cataloglib to pinax (**breaking**)
- **model:** Remove unit_of_measure from AggregateDataset
- **statcan:** Make NDM constants and utilities public

## [0.4.0] — 2026-04-13

### Bug Fixes

- **sources:** Correct NDM frequency code map; add StatCan catalog guides
- WDS POST endpoint, invalid PIDs, and NDM publication identifier
- **sources:** WDS getCubeMetadata is POST not GET
- **sources:** Wire resolved concept refs into DSD dimensions

### Documentation

- Comprehensive rewrite + archive stale design docs
- **claude:** Add PROV-O to standards list and glossary

### Features

- **sources:** StatCan CSV → wide-format Parquet data download
- **store:** Rework lineage to PROV-O spec; resolve (latest) in ingest_data
- **store:** Dataset lineage — record_lineage, upstream_of, downstream_of
- **query:** Cross-entity filters — publishes() and serves()
- **store:** Structural traversal — local_registry, code_map, codelist_for, get_structure, datasets_using_codelist, related_by_codelist
- **api:** Public API smoke tests — verify all cl.* exports and cl.query DSL
- **sources:** SDMX bridge — dataset_from_dataflow returns AggregateDataset + codes_dict
- **store:** Code index population via put(codes=...) — Path A (#19)
- **store:** Generalize query() to Agent, DataService, Distribution (#18)
- **query:** Composable ExistsFilter DSL — has_code, has_dimensions, distribution (#17)
- **store:** Per-variant CRUD tests and unit_of_measure_fr column (#13)
- **store:** Extract schema module with configurable languages (#12)
- **model:** Dataset variant hierarchy (#11)
- **sources:** Bilingual NDM metadata — fetch EN+FR endpoints and merge
- **scripts:** StatCan catalog bootstrap script and curated dataset YAML
- **sources:** WDSClient, NDMClient, and StatCan ingest functions
- **sources:** Add StatCan WDS Cube types and SDMX structure builders
- **sources:** Add generic CKAN connector

## [0.3.0] — 2026-04-12

### Documentation

- Fix three-layer diagram dark mode; add watchfiles for macOS hot-reload

### Features

- Catalog folder abstraction — CatalogStore.create/open/open_or_create

## [0.2.0] — 2026-04-12

### Documentation

- Document ingest_data, Distribution handoff, and Polars workflow
- Simplify SDMX ingest examples — resolve() fetches all descendants
- Fix pipe escaping in table, add dark mode toggle, GitLab icon

### Features

- Add ingest_data() — stream observation data to Parquet, link as Distribution

## [0.1.0] — 2026-04-12

### Bug Fixes

- Replace --block-network with correct integration/live test split

### Documentation

- Add MkDocs site with overview, tutorial, and mermaid diagrams

### Features

- Complete MVP — publisher mapping, FTS, persistent storage, live SDMX test
- Initial MVP — domain model, DuckDB catalog store, SDMX ingest


