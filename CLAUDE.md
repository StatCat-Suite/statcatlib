# statcatlib

A Python library for building queryable open data catalog engines.
Designed for developers working with statistical and open data catalogs
(DCAT-AP, StatDCAT-AP, CKAN, SDMX, PROV-O).

## Project philosophy

- **The catalog is the materialized graph.** Ingest pulls the full structural
  model into one DuckDB database. SQL JOINs are the graph traversal. URNs are
  the links, playing the part of RDF URIs as SQL foreign keys.
- **No duplication — only links.** statcatlib owns the catalog star schema.
  sdmxlib owns the SDMX structural tables (codelists, DSDs, dataflows).
  statcatlib's `Dataset` links to sdmxlib's tables via `sdmx_dataflow_urn`;
  it does not copy or re-model what sdmxlib already represents.
- **Extensible by design.** Any future model with a DuckDB representation
  (GIS, unit-of-measure ontology, etc.) follows the same pattern: ingest its
  tables into the shared database, add a reference column to `datasets`, JOIN
  to query. No architecture changes needed.
- **DCAT supplies the vocabulary; attrs classes hold the data.** We borrow
  DCAT-AP's vocabulary and StatDCAT-AP's statistical extensions and represent
  them as attrs classes, with no RDF runtime or triple store.
- **statcatlib depends on sdmxlib, in one direction only.** sdmxlib knows
  nothing about statcatlib. The catalog domain model (`model/`) takes only
  `InternationalString` from it; sdmxlib's SDMX model types (`Dataflow`,
  `DataStructure`, `Code`, …) never appear in a domain model field.
- **Query surface matters as much as the model.** This library powers chatbots,
  CLI tools, and analytical workflows. The query API must support full-text
  search, faceted filtering, structural queries (dimensions, codes), and
  aggregation counts.

## Architecture

```
src/
    statcatlib/
    ├── model/          # Domain model — attrs classes, no sdmxlib imports
    │   ├── __init__.py
    │   ├── catalog.py       # CatalogRecord, CatalogDescription
    │   ├── dataset.py       # BaseDataset and its five kinds, Variable
    │   ├── distribution.py  # Distribution, DataService
    │   ├── agents.py        # Agent, ContactPoint
    │   ├── temporal.py      # TemporalCoverage, Frequency
    │   ├── spatial.py       # SpatialCoverage
    │   ├── classification.py # Standard
    │   ├── quality.py       # QualityAnnotation, ProvenanceStatement
    │   ├── licence.py       # LicenceDocument
    │   ├── skos.py          # Concept, ConceptRef, ConceptScheme
    │   └── types.py         # Shared types, InternationalString re-export
    ├── store/          # DuckDB-backed query and write engine over one edition
    │   ├── __init__.py
    │   ├── store.py         # _Store (private engine), EditionView, QueryBuilder
    │   ├── working_copy.py  # WorkingCopy, Edition, the journal rule, the seal
    │   ├── inventory.py     # InventoryWriter, InventoryStorage, LocalInventoryStorage: catalog.json, inventory/, CURRENT
    │   ├── blob.py          # BlobInventoryStorage, BlobLocation, TokenIdentity, pull_edition: the Inventory on object storage and the reader's cache (`statcatlib[blob]`)
    │   ├── cross_product.py # The cross-product rules (§6.5 items 4, 7, 8), stale editions
    │   ├── schema.py        # DDL: statcat namespace, MAP columns, use_statcat
    │   ├── lance.py         # LanceDB search index (BM25 + vector)
    │   ├── scopes.py        # Scope-based graph traversal
    │   ├── row.py           # Row — dict returned by .select() projections
    │   ├── sentinel.py      # UNLOADED sentinels for selective loading
    │   └── xhtml.py         # XHTML → markdown for reference metadata
    ├── sources/        # Connectors that ingest into the catalog
    │   ├── __init__.py
    │   ├── sdmx.py          # ingest_sdmx() — writes sdmxlib tables + catalog record; ingest_dataflows(); ingest_data()
    │   └── ckan.py          # CkanClient, ingest_ckan()
    ├── cli/            # The `statcat` command (Typer): build-index, verify-catalog, doctor, prune, upload, advance-current, gc, release, admin
    │   └── __init__.py
    ├── catalog.py      # Catalog (create, open), Product, NoLiveEditionError
    ├── admin.py        # CatalogAdmin: create (blob), rollback, release, cancel, set_embargo, describe, advance_current, supersede_schema, prune; local and blob
    ├── jobs.py         # The jobs configuration: load_jobs_config, RetentionPolicy, AccessPolicy, ExpiryPolicy (Phase 5 D7); decode_registration
    ├── gc.py           # collect_garbage, GcReport, GcStoppedError: the GC job, `statcat gc` (Phase 5 D10)
    ├── release.py      # ReleaseJob, ReleaseReport, ReleaseRefusal, refusal_record: the release job, `statcat release` (Phase 5 D1 to D5, D9)
    ├── access.py       # check_access, AzureReaderListing, ReaderListing: the release job's access precondition (Phase 5 D8)
    ├── embargo.py      # EmbargoReader: embargoed and live editions in every state, for the preview and pre-materialisation (Phase 5 D12)
    ├── checks.py       # Seal checks: SealCheck, conf_status
    ├── diagnostics.py  # verify_catalog(), doctor(): the integrity and support checks, stale data editions
    ├── query.py        # Composable filter objects (q.has_code, q.within, ...)
    ├── expr.py         # Sub-traversal expressions for scopes (sc.each)
    ├── bundle.py       # The `statcat` manifest section: catalog_section, check_catalog, check_catalog_no_index
    ├── upload.py       # upload_edition, UploadReport, UploadCheckError: a sealed edition to Azure Blob Storage and `pending/`
    ├── testing.py      # temporary_catalog(); synthetic_catalog(); the CODR generator (codr_structures, codr_product, codr_corpus); inventory_corpus
    ├── urn.py          # Convenience URN builders for SDMX artefacts
    └── __init__.py     # Public API re-exports
```

## Key design decisions

### Domain model

- **Plain attrs inheritance** for dataset type hierarchy:
  `BaseDataset` → `OpenDataset`, `AggregateDataset`, `MicrodataDataset`, `GeospatialDataset`, `PublicationDataset`. Use `DatasetT = TypeVar("DatasetT", bound=BaseDataset)`
  for generic code on `get()` and `query()`.
- **`AggregateDataset` links, does not embed.** It carries `sdmx_dataflow_urn`
  as a foreign key into sdmxlib's `dataflows` table — not copies of the DSD,
  codelist, or dimension data. Structural queries traverse the link via SQL JOIN.
- **`InternationalString`** reused from sdmxlib for all multilingual fields.
  This is a pure value type with no SDMX-specific coupling.
- All domain objects use `@define` (mutable). Use `attrs.evolve()` for copies.
- Fields that reference controlled vocabularies use `Concept` (a lightweight
  id + label type), not raw strings.

### Query surface

A `Catalog` (`catalog.py`) is a directory of products, each a chain of
immutable editions. Two class methods return one, and the constructor raises
`TypeError` naming them:

```python
cat = Catalog.create("catalog_dir", exist_ok=True)  # writable; creates or reopens
cat = Catalog.open("catalog_dir")                   # read-only; writes nothing
cat = Catalog.open(BlobLocation(...))               # read-only over object storage; views write to cache_dir alone
```

`statcatlib.testing.temporary_catalog()` creates a writable catalog in a
temporary directory, in place of statcatlib 0.11's `Catalog(":memory:")`.

A product's working copy, its one unsealed edition, takes the writes, and an
`EditionView` serves the reads:

```python
with Catalog.create("catalog_dir", exist_ok=True) as cat:
    wc = cat.product("lfs").working_copy()
    ingest_sdmx(wc, registry)
    wc.seal()

with Catalog.open("catalog_dir") as cat:
    view = cat.product("lfs").view()
    view.query(AggregateDataset).limit(5).collect()
```

- `Catalog.product(id)` returns a `Product`; the id names a directory, so it
  holds only letters, digits, `.`, `_` and `-`. `Catalog.products()` lists
  the products with a live edition, and `Catalog.refresh()` re-reads the
  Inventory. `Catalog.close()` closes every view the catalog returned.
- `Product.view(*, embedding_model=None, query_prefix="")` returns an
  `EditionView` over the live edition as of the last `refresh()`. The view
  stays on that edition; a process that follows the live edition calls
  `view()` again. A product with no live edition raises
  `NoLiveEditionError`.
- `Product.working_copy(*, kind=None, lifecycle="revisable", resume=False,
  embedding_model=None, document_prefix="", query_prefix="")` returns a
  `WorkingCopy`. On a catalog from `open` it raises `RuntimeError`. A
  product with an unsealed edition raises `WorkingCopyExistsError` unless
  `resume=True`, and one recorded with another lifecycle raises
  `InventoryRuleError(rule="lifecycle")`. `kind` is `"data"` or
  `"structure"`; `None` takes the recorded kind (`statcat._meta.product_kind`
  on a resume), or `"data"` for a new product. Another kind than the
  recorded one raises `InventoryRuleError(rule="kind")` before the build.
- `WorkingCopy` holds the write methods: `put`, `put_concept`,
  `add_lineage`, `add_language_alternates`, `bulk_load`, `transaction`,
  `build_index`; on a structure product's, `fill_structures`
  (`sdmxlib.edition.fill_structures`: full artefacts by family, agency, id
  pattern and URN); and on a data product's, `fill_dataflows`
  (`sdmxlib.edition.fill_edition`: dataflow closures and observations, each
  codelist cut to a partial, the map of cuts merged into
  `statcat._meta.partial_of` between two writes of
  `statcat._meta.fill_in_progress`). `wc.registry` is the edition's writable
  `sdmxlib.LocalRegistry`: structures through `ingest`, observations through
  `write_observations`. `wc.view()` reads the working copy's own writes.
  `seal(checks=())` returns an `Edition`, `close()` leaves the edition
  unsealed for `working_copy(resume=True)`, and `discard()` deletes it. After
  a seal or a discard, every method on the working copy and on its views
  raises `WorkingCopyClosedError`.
- `EditionView` holds the read methods and no write method: the four query
  operations below, the label helpers, the scopes, the index properties and
  `registry`, sdmxlib's read surface (`get`, `query`, `obs`).
- `Catalog` names the replacement of a moved query method:
  `cat.query(...)` raises `AttributeError` naming
  `cat.product(id).view().query`. `Catalog.search` and `Catalog.facets`
  raise `NotImplementedError`; search and facets run on one product's view.

`WorkingCopy` and `EditionView` both delegate to one private class, `_Store`
in `store/store.py` (design decision P8).

Four query operations on `EditionView`:

1. `get(cls, id)` → direct lookup by identifier (generic, narrows return type)
2. `query(cls, **filters)` → structured query, returns `QueryBuilder` for
   chaining (generic, narrows return type)
3. `search(text, lang=)` → BM25 search via LanceDB (requires
   `statcatlib[search]` and an index in the edition's `search/`)
4. `facets(*fields)` → aggregation counts per field value (not generic,
   counts across all the edition's datasets)

`search()` and `facets()` are intentionally not generic — searching and
counting span the whole edition. Use `query(AggregateDataset)` when you need
type-narrowed results.

`QueryBuilder` supports chaining: `.filter()`, `.from_ids()`, `.search()`,
`.hybrid_search()`, `.include()`, `.full()`, `.sort_by()`, `.limit()`,
`.offset()`, `.with_facets()`, then a terminal: `.execute()` →
`SearchResult[DatasetT]`, or `.collect()`, `.all()`, `.first()`, `.one()`,
`.count()`, `.exists()`.

**Selective relationship loading** — `.include(*rels)` declares which
relationships to batch-load. Default (no `.include()`) loads all 18. First
`.include()` call switches to a whitelist; subsequent calls accumulate.
`.full()` resets to loading everything. `get()` always loads all relationships
regardless. Valid names match model field names: `publisher`, `creator`, `contact_point`,
`frequency`, `licence`, `themes`, `subject`, `dataset_type`, `keywords`,
`spatial_coverage`, `distributions`, `conforms_to`, `quality_annotations`,
`provenance`, `dimension_names`, `variables`, `feature_types`, `authors`.
Defined in `VALID_INCLUDE_RELS`, exported as `sc.VALID_INCLUDE_RELS`. Unknown names raise `ValueError`.

**UNLOADED sentinel** — fields not in `include_rels` are set to a
`_UnloadedType` sentinel (`make_unloaded(field)`, cached per field name in
`store/sentinel.py`). Accessing any attribute, iterating, `len()`, or
indexing raises `NotLoadedError(field)` (subclass of `AttributeError`).
`__bool__` returns `False` so `if ds.publisher:` works without raising.
FK-null special case: if the FK column is NULL in the main row, the field
returns `None` regardless of `include_rels`. `is_unloaded(value)` and
`NotLoadedError` are exported from `statcatlib.__all__`.

**Label lookup** (GH-91, `docs/design/label-lookup.md`). Every label,
filter and search `lang` is keyword-only and required; nothing defaults to
English. Label calls take `Langs` (`statcatlib/labels.py`: a tag or a
sequence of tags, normalised by `_as_langs`, the first held tag answers);
search takes exactly one tag and raises `TypeError` for a sequence. A
malformed tag raises `sdmxlib.InvalidTagError`. Labels come back as
`sdmxlib.LocalisedString` (`.text`, `.lang`). Single lookups
(`CodelistScope.label`, `CodesScope.get`, `ConceptsScope.get`) raise
`MissingTranslationError` (a `MissingTagError`, so a `KeyError`) when a
required label holds none of the tags. Bulk calls return `None` per missing
label and list a `Gap(key, entity, field, langs)` in `.gaps`: `Labels` (a
`Mapping`), `RowList`, `ValueList`. `batch_labels` raises `UnknownCodeError`
(`.missing`, the (urn, code_id) pairs) for a code the codelist does not hold.
`EditionView.preference(lang=)` gives a tag with its language pairs;
`language_counts()` counts texts per tag. The SQL lives in
`statcatlib/_lang_sql.py` (`pick_map`, `localized_map`, `spatial_key_sql`),
with positional `?` parameters and no macros, so it runs on read-only
connections.

**Projection modifiers** bypass full object reconstruction:
- `.select(*cols, lang=)` — sets `Row` projection. Use `.rows()` / `.row()`
  as terminals (return `RowList` / `Row | None`). Single SQL query, no
  `store.get()`. A MAP column gives `title` (text or `None`) and
  `title__lang` (the tag that answered). `Row` is a `dict` subclass in
  `store/row.py` that adds attribute-style access (`row.identifier`).
  Exported as `sc.Row`.
- `.scalars(col, lang=)` — sets flat value projection. Use `.values()` /
  `.value()` as terminals (return `ValueList` / `Any | None`). A MAP column
  yields `LocalisedString | None`.
- Entity terminals (`.collect()`, `.first()`, `.one()`, `.execute()`) raise
  `ValueError` when a projection modifier is active.
- `.exists()` — terminal returning `bool` via `SELECT 1 ... LIMIT 1`.
- Allowed columns: `_SELECTABLE_COLUMNS` (identifier, kind, status, issued,
  modified, landing_page, version) and `_MAP_SELECTABLE_COLUMNS` (title,
  description — require `lang` parameter).

`.sort_by()` supports MAP columns (e.g. `title`) via the `lang` parameter:
`.sort_by("title", lang="en")`, sorting on the first held tag's text
(`COALESCE(d.title[?], …)` from `pick_map`). `select`, `scalars` and
`sort_by` keep `lang=None` for flat columns and raise `ValueError` for a MAP
column given none.

Structural filters (e.g. `q.has_code("GEO", "ON")`) JOIN through
`sdmx_dataflow_urn` into sdmxlib's tables: `sdmx.dataflow` →
`sdmx.dsd_component` → `sdmx.code`. statcatlib keeps no copy of the codes.

**Hierarchy descent** — `q.within(dim, root)` and
`q.has_code(dim, q.descendants_of(root))` match any code beneath *root*.
Descent is **strict** (the root itself does not match) with
`include_self=True` to widen it, matching sdmxlib's `q.hcode.ancestors`.

sdmxlib decides which Hierarchy applies. The filter
projects `sl.q.hierarchy_applicability` — a `Frame`, so a `SqlRelation` —
and splices it as one `LEFT JOIN` on `dataflow_urn`. Nothing is
enumerated client-side. statcatlib owns exactly one decision here, the
fallback: where no HierarchyAssociation applies, it reads the codelist's
intrinsic parent chain from `sdmx.code.ancestor_ids`. That is a statcatlib
policy, not an SDMX rule, which is why it lives in `query.py` and the
rest does not. Do not reintroduce hierarchy traversal or URN string
surgery here — that was deleted deliberately (sdmxlib#372).

MAP column filters in `statcatlib.query`:
- `MapCondition` — condition on a MAP column inside a bridge-table
  `ExistsFilter` (e.g. `dataset_spatial.label`, `dataset_keyword.keyword`).
  Its `key` is a tag tuple; it tests the first held tag's text.
- `MapFilter` — direct WHERE clause on a dataset MAP column
  (e.g. `COALESCE(d.title[?], …) ILIKE ?`). Supports `eq` and `ilike`
  operators; `key` is a tag tuple.
- Convenience functions: `has_spatial(label, lang=)`, `has_keyword(kw, lang=)`,
  `title_contains(text, lang=)`, `description_contains(text, lang=)`, each
  with a required `lang`.
- `has_spatial_key(key)` filters by a spatial facet key: a coverage's `uri`,
  else `sha256:` + the hash of its label map (`_lang_sql.spatial_key_sql`,
  LL-D5). A key in no language; regions that differ in any translation get
  separate keys. `facets("spatial")` and `spatial_labels(lang=)` use it.
- `query(Agent | DataService | Distribution, **kw)` raises `ValueError` for
  a filter key its spec does not list; agents have no `name` filter.

Scope-based traversal supports `CodelistsScope` (via `view.codelists`
property) parallel to `ThemesScope` (`view.themes`). Both support
`.enrich()` with `sc.each("datasets")` expressions. `CodelistScope` also
has `.label(lang=)` for quick name lookup via `sdmx.localized_text`,
returning `None` for an unknown codelist.

The codelist scopes have no `.lang()` setter (LL-D4); each terminal takes
`lang=`. `CodelistsScope.filter(text_contains=, lang=)` filters by name or
URN. Enriched `.rows(lang=)` on `CodelistsScope`, `CodelistScope` and
`SchemeScope` gives `label` and `label__lang`, `None` and a gap where the
label holds none of the tags; there is no ID or URN fallback.
`SchemeScope.labels(lang=)` returns `Labels[str]` keyed by notation.

**Batch label resolution** — `CodelistScope.batch_labels(code_ids, lang=)`
resolves labels for many codes in a single SQL query, returning
`Labels[str]` in request order. `CodelistsScope.batch_labels(pairs, lang=)`
does the same across multiple codelists using a VALUES JOIN, returning
`Labels[tuple[str, str]]` keyed by `(codelist_urn, code_id)`. An
untranslated code is `None` with a gap; an unknown code raises
`UnknownCodeError`.

**Lazy graph traversal** — `DatasetScope.upstream()`, `.downstream()`, and
`.related(edge)` return `QueryBuilder[BaseDataset]` (not `list[BaseDataset]`).
They collect the matching IDs via SQL, then call
`self._store.query(BaseDataset).from_ids(identifiers)` on the `_Store`. Callers chain
`.filter()`, `.include()`, `.sort_by()` etc. before calling a terminal.

### Storage — one DuckDB database per edition

Each edition's `metadata.duckdb` holds two schema owners:

- **`statcat` schema** — catalog star schema (`store/schema.py`): `dataset`,
  `agent`, `contact`, `frequency`, `licence`, `standard`, `concept_scheme`,
  `concept`, `concept_relation`, `concept_scheme_top_concept`,
  `dataset_theme`, `dataset_subject`, `dataset_keyword`, `dataset_spatial`,
  `dataset_standard`, `distribution`, `data_service`, `service_dataset`,
  `quality_annotation`, `provenance`, `variable`, `feature_type`, `author`,
  `dimension_name`, `catalog_theme_taxonomy`, `lineage`, `language_alternate`,
  `_meta`
- **`sdmx` schema** — SDMX structural tables owned by sdmxlib (schema 2.55).
  Catalogue spine (`artefact`, `localized_text`, `annotation`,
  `annotation_text`, `artefact_ref`, `fetch_scope`); item tables (`code`,
  `concept`, `category`, `agency`, `organisation_contact`, `data_provider`,
  `metadata_provider`); structure arms (`dsd_component`, `dsd_group`,
  `group_dimension`, `dataflow`, `provision_agreement`,
  `metadata_provision_agreement`, `categorisation`, `hierarchy_association`,
  `hierarchy_meta`, `hierarchy_level`, `hierarchy_node`); metadata
  structures (`metadata_structure`, `metadata_attribute`, `metadataflow`,
  `metadata_set`, `metadata_target`, `metadata_declared_target`,
  `metadata_value`); codelist composition (`codelist_extension`,
  `code_selection_member`); constraints (`data_constraint`, `cube_region`,
  `region_key_value`); mappings (`representation_map`, `value_map`).
  Codelists, DSDs, ConceptSchemes etc. live in `artefact` keyed by URN —
  there are no separate per-type spine tables.

  One view matters downstream: `hierarchy_applicability` resolves which
  Hierarchy applies to a component in a dataflow's context, scoped
  associations outranking unscoped ones at `rank = 1`. `q.within()`
  reads it rather than restating the rule (see "Structural filters").

  An absent reference is `NULL`, not `''` — never compare against the
  empty string here.

  sdmxlib refuses an edition on another store schema with
  `sdmxlib.StoreSchemaError`: `LocalRegistry.edition` on `Product.view`'s
  path, and `LocalRegistry.build` on `Product.working_copy`'s. statcatlib
  runs no `sdmx` guard of its own. An sdmxlib that bumps its store schema
  therefore means sealing every product again. A working copy of a product
  with no live edition at this schema builds on its live edition at a schema
  in `sdmxlib.storage.schema.UPGRADABLE_FROM` (`working_copy.base_entry`,
  GH-180): `LocalRegistry.build(upgrade=True)` upgrades the copied store, and
  the old edition stays live for older readers (sharded catalog spec §9.2).

  The `statcat` schema has its own guard (`_refuse_statcat_schema_mismatch`,
  GH-39), which `_Store._over` runs, so `Product.view` and
  `Product.working_copy` both run it. `statcat._meta` records
  `schema.SCHEMA_VERSION` when the schema is created in a product's first
  edition; later editions copy it with `metadata.duckdb`. The guard refuses
  any other value, or none, with `IncompatibleCatalogError`, and an edition
  with no `statcat` schema raises `RuntimeError`. Bumping `SCHEMA_VERSION`
  therefore also means rebuilding every catalog.

**Names inside one engine** — a `Catalog` attaches every edition it views to
one `sdmxlib.EditionEngine`. `_Store._cursor()` runs
`USE "<catalog_name>".statcat` on each per-thread cursor
(`schema.use_statcat`), so unqualified and two-part names (`statcat.dataset`,
`sdmx.code`) resolve inside that edition's catalog. Every
`information_schema` query filters by `current_database()`. New SQL goes
through `_cursor()`, never through a raw connection.

**Edition contract** — sdmxlib owns the documents: `catalog.json`, `CURRENT`
and the Inventory's roots and leaves (`sdmxlib.inventory`), and each
edition's `manifest.json` (`sdmxlib.edition`). statcatlib writes the
Inventory and seals editions:

- **The Inventory writer.** `InventoryWriter` (`store/inventory.py`) is the
  only code that writes `catalog.json`, `inventory/` and `CURRENT`. It
  creates `catalog.json`, each leaf and each root with
  `sdmxlib.storage.create_exclusive`: a staged file, fsync, `os.link` to the
  name, unlink, fsync the directory. It replaces `CURRENT` only with a higher
  `seq`. `commit(change, *, kind, reason)` re-reads the head and re-applies
  `change` after each lost race, and raises `InventoryContentionError` after
  `MAX_RACES` (8); a `change` that returns `None` writes nothing and `commit`
  returns `None`, and `Change.now` sets the version's time, which the change's
  rules were given. sdmxlib's refusals become `InventoryRuleError`, and a
  `fast-forward` refusal becomes `NonFastForwardError`. `advance_current()`
  moves `CURRENT` forward to the head the read protocol finds, never back. `Catalog.create`
  refuses a filesystem without hard links. Every root carries
  `previous_root_sha256` and `changes` from root `seq - 1` and its leaves
  (Inventory 1.2, GH-125), and `try_commit` raises
  `InventoryWriteRefusedError` for a `catalog.json` at 2.x, decoded with
  `decoder="stage-1-writer"`, or a base more than 5 minutes ahead of the clock.
  Each entry a seal or the journal repair records carries `dataflows`,
  `pull_bytes` and `artefacts`, data and structure entries alike
  (`sdmxlib.inventory.routing_fields`, GH-98, GH-125 part 4);
  `verify-catalog` checks them.
- **The storage seam.** `InventoryWriter(root)` takes a directory or an
  `InventoryStorage`. The rules stay in the writer, and the storage holds
  `read`, `create`, `write_leaf`, `advance_current`, `now` and `actor`.
  `LocalInventoryStorage` keeps the link and rename publish above.
  `BlobInventoryStorage(location, *, actor=None, clock=None)`
  (`store/blob.py`, `statcatlib[blob]`) writes each root with one
  `put(mode="create")`, each leaf its version changes with one unconditional
  Put and no existence check, on every store, and `CURRENT` by a conditional
  write on its `e_tag`. It takes its time from the `Date` of an anonymous
  `HEAD`, refusing a machine clock more than `MAX_CLOCK_SKEW` (30 s) ahead,
  and its actor from `TokenIdentity`'s `oid`, else a given value, else a
  refusal. A failed `CURRENT` move logs a WARNING, since the root is the commit
  point. A blob writer's cross-product rules read each incoming manifest through
  `ManifestArtefacts(storage.read)`. `_ObjectOps.list(prefix)` lists a prefix in
  pages, for the jobs.
- **The upload.** `upload_edition(edition_dir, location, *, release_at=None)`
  (`upload.py`, `statcat upload`, `statcatlib[blob]`) is Azure-only, and refuses any
  other store with `TypeError`. It creates each data file, then each file of the
  edition, then `manifest.json`, each with one `put(mode="create")`, so Azure keeps its
  MD5; a file the store holds stays. It verifies with `check_edition(at="receive",
  lookup=)` and `verify_remote` through `AzureBlobRest`, a bearer `HEAD`, deferring
  references only on an edition with no bindings, then creates
  `pending/<product_id>/<edition_id>.json`. A finding raises `UploadCheckError` and
  registers nothing. It reads and writes nothing under `catalog.json`, `inventory/` or
  `CURRENT`, and only `statcat upload` reads the environment.
- **GC.** `collect_garbage(location, policy, *, storage=None, dry_run=False,
  forecast=None, discard=())` (`gc.py`, `statcat gc`, `statcatlib[blob]`) reads the
  Inventory back through `gc_window` and the newest `keep_roots` roots, the
  `pending/` registrations and every kept and registered manifest, then deletes
  retired edition directories (manifest first), unreferenced `data/` files older
  than `upload_grace` and old registrations. It stops with `GcStoppedError`, deleting
  nothing, when it cannot read that Inventory, fails a product closed when one of its
  manifests cannot be verified, and never touches `inventory/` or `history/`. Each
  event is a record on the `statcatlib.gc` logger; `statcat gc` prints them as JSON
  lines on standard output.
- **The release job.** `ReleaseJob(location, config, *, rest, listing,
  storage=None).run(*, dry_run=False)` (`release.py`, `statcat release`,
  `statcatlib[blob]`) is one run over a catalog in object storage, and the only
  writer of Inventory versions on a server. It refuses an opted-in catalog,
  moves `CURRENT` to the head, runs the access precondition, then commits up to
  three versions, each through `InventoryWriter.commit` with a change that
  returns `None` when nothing changes. The fold (kind `seal`) records each
  `pending/` registration the head does not record as `embargoed`, after its
  checks in order: `pending-document`, `too-old`, `manifest`, `canonical-form`,
  `files` (`verify_remote` over every tier), `lifecycle` (`fold_lifecycle`),
  `kind`, `chain`, `final` (skipped when the compared edition records another
  `canonical_form`), and for an edition with no binding `references`
  (`check_edition(at="receive", remote=, structures=)` on a pulled copy). Two
  passing registrations of one product, `previous` and schema are each refused
  (`pending-fork`), an embargoed entry a new one corrects is withdrawn
  (`supersede_pending`), and `drop_until_stable` drops each product the
  cross-product rules or the manifest SHA-256 check refuse. The release step
  (kind `release`) writes the refusal record (`refusal_record`: the root's
  `extensions.statcat.release`, `since` carried, capped at 500) and, when the
  access check passed and the head's `embargo` is off, releases what sdmxlib's
  `release_due` and the rules accept. Retirement (kind `retire`) commits
  `retire_change` at `now - retire_after`. Each of the three steps catches its
  own store, manifest and contention errors, logs `step.failed`, and the run
  goes on. Each event is a record on the `statcatlib.release` logger;
  `statcat release` prints them as JSON lines on standard output. The catalog
  lock and expiry are Phase 5 Part 6.
- **The access precondition.** `check_access(report, allowlist, sentinels)`
  (`access.py`) passes when every blob-read role assignment that applies to the
  catalog's container names a principal on `[access] allowlist`, a group by its
  own object id, and the listing holds every sentinel assignment.
  `AzureReaderListing` lists the assignments at the container scope with
  `$filter=atScope()` and reads each role definition at the storage account,
  through `httpx2` under a two-action custom role; it reads no directory object.
  A listing error, a missing sentinel and an outsider each skip the release
  step and leave the fold and retirement to run.
- **The cross-product rules.** `commit` runs `InventoryWriter.refusals`
  (`store/cross_product.py`) on every change that makes an entry live or
  embargoed, and raises the first `CrossProductRuleError` by product id:
  item 7 `structure-home` (a structure edition entering live holds a full
  artefact another structure product holds live), item 4 `full-artefacts`
  (a data edition's full artefact or `partial_of` matches no live or
  embargoed edition of its structure home, a cut codelist has no home, or a
  full artefact with no home differs from another data product's copy live
  after the version), item 8 `publish-order` (a data edition entering live
  matches only an embargoed home edition). The rules compare editions of
  different products only, and an entry with entries at its own canonical form
  only (`canonical_form_of`: the entry's `canonical_form`, else
  `canonical_form_at`, form 1 below store schema 2.55; a data edition whose
  home holds a URN only at another form is refused under item 4, GH-185). They read an incoming edition's artefacts through
  the writer's `ManifestArtefacts` (manifest SHA-256 checked, cached by edition
  and SHA), and every other entry's from its leaf entry when filled, else from
  its manifest (`cross_product._records`); a partial with no `partial_of` is skipped. Stale data editions
  (live or embargoed, holding a copy no live or embargoed home edition
  holds) are allowed and derived, never recorded: `stale_editions` lists
  them for `verify-catalog` and `doctor`. `homeless_partials` lists, for
  `doctor`'s `partials with no structure home` warning, each partial of a
  live or embargoed data edition whose URN no structure edition holds full. `cross_product` imports only
  sdmxlib; `refusals` returns `Refusal` values, which the writer turns into
  `CrossProductRuleError` (defined in `store/inventory.py`).
- **Seal steps.** `WorkingCopy.seal(checks=())` settles the journal; runs
  the checks against `wc.view()`, on a structure working copy
  `bundle.structure_content` (a dataflow, binding or partial), and on a data
  working copy `recut_partials` (each partial whose `partial_of` the previous
  edition, or a resumed 0.23 fill, recorded at another canonical form gets one
  recomputed against the structure editions at this form, merged into
  `_meta.partial_of`; a partial none bears out is a finding, GH-185) and
  `unvouched_partials` (a fill that stopped before its record, or a partial
  cut outside `fill_dataflows` that would carry the previous manifest's
  `partial_of`); a finding raises `SealCheckError` and leaves the working copy
  open; raises `NonFastForwardError` when its base is no
  longer the live edition; runs the cross-product pre-check
  (`_cross_precheck`: the rules over a provisional leaf, the working copy's
  artefacts fingerprinted from its store by `StoreArtefacts`; skipped when
  no rule could refuse it, `_may_be_refused`), whose `CrossProductRuleError`
  leaves the working copy open; rebuilds the search index from the edition's
  rows and drops the carried tables; computes the `statcat` section with
  `catalog_section(store, kind=..., lifecycle=...)`; closes the store and registry; calls
  `sdmxlib.edition.seal(partial_of=...)` with `_meta.partial_of` kept to
  the URNs the store holds as partials, which writes the journal entry and
  then the manifest; on a structure edition, or one whose manifest lists a
  partial with `partial_of`, runs the publish check
  (`check_edition(at="publish", structures=..., fingerprints=False)` with
  `check_catalog`, given the other structure products' live and embargoed
  editions; `fingerprints=False` skips recomputing the fingerprints the
  seal just wrote, where the journal repair and `verify-catalog` recompute
  them; a
  partial with no structure edition in the catalog is a finding; a finding
  raises `EditionCheckError` and leaves the edition unrecorded); records
  the edition in one Inventory commit, live when the catalog's embargo is
  off, where the cross-product rules run again (an edition another writer's
  journal repair recorded with the same `manifest_sha256` counts as
  recorded); and clears the journal entry.
- **The batched seal.** `Catalog.seal(working_copies, *, checks=())` runs
  those steps for one working copy per product in four passes: the
  structure pass (pre-check each structure working copy, then the
  cross-product pre-check of the pass's working copies together, then seal);
  the structure-check pass (each structure edition's publish check, given
  the batch's other structure editions in place of their products' recorded
  ones, repeated until it drops none); the data pass (every data pre-check,
  then the cross-product pre-check of the pass together with the batch's
  structure editions (`precheck_refusals`, dropping refused ones until a
  pass drops none), before any data seal, then the publish check of each
  data edition with partials, given the batch's structure editions in place
  of their products' recorded ones); then one Inventory commit that leaves
  out each product sdmxlib's rules or the cross-product rules refuse, and
  each edition whose check was given a left-out one. Each pre-check's
  journal repair leaves out the batch's other products. It returns `SealOutcomes(sealed, refused)`, keyed by
  product id. A crash during a batch can leave its products recorded across
  several versions, each by its product's next `working_copy()`.
- **The journal rule.** `settle_journal` (`store/working_copy.py`; its
  module docstring has the table) runs when a working copy starts or
  resumes, at the start of a seal and after its record. It is catalog-wide:
  against the newest root it clears the product's entries whose edition the
  root names or tombstones, or whose edition has no manifest; it records
  every product's sealed, unrecorded editions in one commit, each with the
  kind its manifest's `statcat` section names, after the publish check of a
  structure edition or of an edition with partials passes, with the
  cross-product rules run on the version, and clears the entries; it clears
  the entry of a refused record, a failed check, or an edition whose check
  was given a refused structure edition, with a WARNING; and it keeps the
  entries on `InventoryContentionError`. It leaves out the products of a
  running `Catalog.seal` (`exclude=`), another product's entry with no
  manifest, and another product with no leaf in the head (its first
  edition, left to its own next `working_copy()`). An unreadable entry of
  the product raises `JournalError`; another product's is skipped.
- **One seal per edition.** A product has one working copy at a time, and
  each working copy seals once into one edition. Nothing writes to a sealed edition: a
  `_Store` over one is not writable, every write method (`add_lineage`
  included) raises `RuntimeError` through `_require_writable`, and the FTS
  index is reused as found, never rebuilt by a query (GH-3).
- **CatalogAdmin.** `CatalogAdmin.open(path | BlobLocation, *, actor=None,
  clock=None)` (`admin.py`) makes the operational changes: `rollback`,
  `release`, `cancel`, `set_embargo(*, on, reason)` and `describe`. Each
  requires `reason`, applies one of `sdmxlib.inventory`'s rules inside
  `InventoryWriter.commit`, so a lost race re-evaluates it against the new
  head, and returns the version's `seq`. Each change reads `storage.now()`
  once and gives it to the rule and the version: the local clock on disk
  (design decision P1), the storage clock on blob (S29: on a server it runs
  under the release identity, and the operator is named in `reason`).
  `advance_current()` moves `CURRENT` forward. `statcat admin` and `statcat
  advance-current` run them over a directory or `az://`.
  `CatalogAdmin.create(BlobLocation, *, actor=None, clock=None)` (`statcat
  admin create AZ_URL`, GH-159) creates a catalog in object storage: it writes
  `catalog.json` alone, by `write_catalog_json`'s create-only Put, and refuses
  a prefix that holds `catalog.json` (`FileExistsError` naming its
  `catalog_id`) or objects under `inventory/`, `products/` or `pending/`
  without one (`IncompatibleCatalogError`). The first root records `embargo:
  false`. `Catalog.create(path)` creates a local catalog. `editions(product)`
  lists every state. No attribute of `Catalog`, `Product` or `EditionView`
  returns one. `describe` writes `{format_version: "3", description}` into
  the root's `extensions.statcat` (`bundle.description_to_json`), every later
  version carries it, and `Catalog.description` reads it.
  `prune(*, older_than, reason, dry_run=True)` is the narrow laptop prune
  (P7), and raises `TypeError` on blob: it retires old superseded and
  withdrawn editions in one `retire` version, built by
  `store.inventory.retire_change` (which the release job shares),
  deletes the directories of editions tombstoned longer than the window and
  the `data/` files no on-disk manifest lists, skips a product
  with a working copy or a journal entry, keeps a structure edition a live
  or embargoed data edition's `partial_of` cites (`cited_structures`), and
  deletes no root, leaf or tombstone. It returns a `PruneReport`.
  `release` and `rollback` raise `CrossProductRuleError` from `commit`.
  `supersede_schema(schema_version, *, reason, dry_run=True)` (`statcat admin
  supersede-schema`, GH-182) ends a store schema rollout (spec §9.2 step 5):
  it moves each product's live entry at an old schema to `superseded` through
  `sdmxlib.inventory.supersede_schema_all`, in one `release` version, reports
  a product live only at that schema as refused (rule `head`), refuses this
  `SCHEMA_VERSION` with `ValueError`, and returns a `SupersedeReport`.
  `rollback` cannot make the superseded entry live again.
- **Section format 3.** The manifest's `statcat` section
  (`bundle.STATCAT_SECTION_FORMAT`) holds `format`, `kind`, `lifecycle`,
  `statcatlib_version`, `datasets` and `search`. `kind` is `"data"` or
  `"structure"`, and `check_catalog` refuses a structure edition that binds
  a dataflow to observations or holds a dataflow, binding or partial
  (`structure_content`). `lifecycle` (`"final"` or `"revisable"`, written from
  0.17, optional to a reader) is the product's; the release job's fold records
  it for a product the Inventory does not record (`fold_lifecycle`), and
  `check_catalog` refuses another value. `check_catalog` runs as the `statcat` extension of
  `sdmxlib.edition.check_edition`.

`docs/catalog-format.md` specifies the layout and the section, and
`docs/design/phase-2a-catalog-editions.md` and
`docs/design/phase-3-structure-products.md` are the designs.

**Annotation overlays and search** — `build_index()` reads
`SEARCH_ANNOTATION_TYPES` (`statcat:searchExclude`, `statcat:searchContext`,
`skos:altLabel`) and records their `annotation_fingerprint` in
`search/index.json` (`EditionView.index_annotations`; the section's
`search.annotations`). An overlay folded into the store changes the
fingerprint: `Product.view()` and `Product.working_copy()` **warn** and
`check_catalog` reports a finding, until `build_index()` is run. Never
rebuild automatically and never make the open fail — a decision recorded on
GH-3. Serve-time overlays are flagged statically by
`overlay_affects_search`.

`WorkingCopy` runs `schema.create_schema(conn, catalog_name)` on a product's
first edition. It creates the `statcat` schema in that edition's catalog and
returns a cursor pointed at it. sdmxlib's registry (`wc.registry`, or
`view.registry` for reads) handles the `sdmx` schema on the same engine.
statcatlib attaches no lake of its own: observations live in the edition's
DuckLake, written through `wc.registry.write_observations`. statcatlib's SQL
JOINs freely across both schemas.

**Search** — LanceDB (optional, `statcatlib[search]`) provides BM25 full-text
search via Tantivy and optional vector search via ANN index. All search
functionality lives in `store/lance.py`. Each edition holds its own index in
`<edition_dir>/search/`. Search text is enriched with theme labels and
dimension names (not just title/description/keywords). `build_index()`
uses batch encoding (256 texts per `encode()` call).

**Embedding reuse** — each embedded search row records `text_sha256`
(`lance.text_sha256`: the SHA-256 of `[model, document_prefix, text]` as a
JSON array). `build_index` reads the stored vectors
(`LanceIndex.carried_vectors`) before `add_bulk` replaces the tables, and
encodes only the texts whose hash has no vector, so a seal with unchanged
text calls `encode` zero times (RFC D21). Vectors are reused only when
`build_index` gets `model_name` explicitly; without it every text is encoded
(a new model object would otherwise mix two models' vectors), and the rows
are hashed under the carried `embeddings.json`'s name.

**One table per language** — the search index is not one table but one
per language, each with its own Tantivy tokenizer: French text stemmed
with French rules, English with English. Tantivy takes one stemmer and
one stopword list per index, and `MatchQuery` selects an index by
*column* rather than by name, so per-language configuration requires
per-language tables. Two consequences worth knowing:

- Each language gets **exact BM25 document frequencies**. Pooled into
  one table, `N` and `avgdl` spanned every language at once, so terms
  common in one language looked rarer than they were in another.
- Queries carry no `lang` filter — table membership *is* the filter.

**Language pairs in search** (format 4, LL-D15). An alternate tag's rows
(open.canada.ca's `en-t-fr`) go to its primary's table: `_by_language(rows,
pairs)` groups by `pairs.get(tag, tag)`, and `_for(lang)` routes an
alternate to its primary through `index.json`'s `language_pairs`. A row's
`lang` column keeps its own tag, and `Hit.lang` is that stored tag, so a
search with `lang="en"` can return `en-t-fr` hits. A row's `document` holds
one tag's text only. `bm25_search_rows` and `search_rows` oversample by
`1 + n` alternates and deduplicate on the entity without its tag (code
`(id, dimension_id, code_urn or code_id)`, concept `concept_urn`,
reference metadata `id`), keeping the best-ranked row. In hybrid search an
entity keeps the row of the ranking that placed it higher, BM25 on a tie.
Rows exist per tag the text holds; no `en` row is added and `zxx` gets no
row.

A language with no Snowball stemmer (LanceDB rejects Chinese, Japanese,
Korean, Catalan) is indexed **unstemmed**, never with another
language's stemmer. Query-side stopwords are per-language too: applied
as one merged set, French `son`/`ton`/`sur` were stripped from English
queries where they are ordinary words.

**Index layout and rebuilds** — tables are named by the edition that wrote
them, `search_<lang>__<edition_id without hyphens>` (`search_fr__019a2b...`),
with `<lang>` spelled as `sdmxlib.tag_alias` spells it. They are reached
through `<edition_dir>/search/index.json`, which also records the
`edition_id`. A working copy carries its previous edition's index
(`LocalRegistry.build(previous=)`). A rebuild (`LanceIndex.add_bulk`) drops
orphaned tables, writes the edition's tables, then commits by replacing the
manifest in one atomic move, so a failure mid-rebuild leaves the carried
index whole and serving. The seal then drops every table another edition
wrote (`LanceIndex.drop_carried`), so a sealed index holds its own edition's
tables only, and none for an edition with no rows. A `LanceIndex` over a
sealed edition is opened with no `edition_id` and raises `RuntimeError` on
any write. The manifest records each language's stemmer and row count,
surfaced as `EditionView.index_layout` — the thing to check after a build,
and populated for BM25-only indexes, which write no `embeddings.json` at all.

`index.json` records `lance._MANIFEST_VERSION`, which is 4, and
`language_pairs` (`{alternate: primary}`); its `languages` keys are
`tag_alias` of primary or unpaired tags. Version 4 renamed the table column
`text` to `document` and added `concept_name` and `concept_description`, so
`ConceptHit` reads its fields from columns. Bump the version only when an
existing field changes meaning or shape; a new field does not bump it.
`lance._READABLE_VERSIONS` is `{4}`: `_Store._over` refuses every other
version, and a manifest with none, with `IncompatibleCatalogError`
(`_refuse_unreadable_index`, GH-40). A version 3 index, written by statcatlib
0.20 or earlier, sits only in editions at store schema 2.52, which sdmxlib
0.96 does not open. `IncompatibleCatalogError` lives in the leaf
module `statcatlib/_errors.py` so `lance.py` can raise it; `statcatlib` and
`store.store` re-export it. Version 2 and older exist only in layouts
statcatlib 0.12 refuses, and a higher version needs a newer statcatlib. That
refusal is stricter than GH-3's warn-and-serve rule, which covers stale
indexes in a format this build reads.

**Multilingual columns** — All multilingual text fields use
`MAP(VARCHAR, VARCHAR)`. Any language is queryable at any time via `title['en']`
subscript syntax. No upfront language configuration needed. Read paths pick
over a tag tuple with `_lang_sql.pick_map` (`COALESCE(col[?], …)` for the
text, a `CASE` for the tag that answered) and never fall back to a tag the
caller did not pass.

### SDMX ingest

Ingest is the operation that materializes a remote SDMX registry into a
working copy's edition. The function lives in `sources/sdmx.py`:

```python
from statcatlib.sources.sdmx import ingest_sdmx

ingest_sdmx(wc, registry)   # writes sdmxlib tables + catalog Dataset rows
```

Under the hood:
1. `require_working_copy` raises `TypeError`, naming `working_copy()`, for
   anything but a `WorkingCopy`, such as an `EditionView`.
2. Call `wc.registry.ingest(registry)` — `wc.registry` is the edition's
   writable `sdmxlib.LocalRegistry`; this writes all SDMX artifacts into
   sdmxlib's `sdmx` schema tables.
3. For each dataflow, create an `AggregateDataset` with `sdmx_dataflow_urn`
   linking to the stored dataflow row, then `wc.put(datasets)` inside a
   `with wc.bulk_load():` block.

`ingest_data(wc, reg, identifier)` writes one dataflow's observations through
`wc.registry.write_observations` into the edition's DuckLake.

`ingest_dataflows(wc, source, dataflows, *, observations=None,
partials=True)` is the partial path: `wc.fill_dataflows` copies each
dataflow's closure and observations and cuts each codelist to the codes the
product uses, then it stores a dataset for each given dataflow. Every cut
codelist needs a structure home (design D11): the seal's cross-product
pre-check refuses one with none (`CrossProductRuleError`). Fill
a data product through `fill_dataflows` or `ingest_dataflows`, never with
`sdmxlib.edition.fill_edition` on `wc.registry`: the map of cuts the seal
passes as `partial_of` is kept only by `fill_dataflows`.

Where statcatlib uses sdmxlib:

- `model/` imports only `InternationalString`, a pure value type.
- `sources/sdmx.py` uses the SDMX model types to build catalog records
  during ingest.
- `store/`, `query.py` and `urn.py` use the registries (`LocalRegistry`,
  `EditionRegistry`), the query DSL (`sl.q`), URNs and the storage schema
  version.
- `catalog.py`, `store/inventory.py` and `store/working_copy.py` build on
  `sdmxlib.inventory` (the Inventory's documents and rules) and
  `sdmxlib.edition` (build, seal, journal, discard).
- `bundle.py`, `checks.py` and `testing.py` build on `sdmxlib.edition` and
  `sdmxlib.testing`.

## Writing style

These rules cover all prose written for this repo: comments, docstrings,
documentation, CHANGELOG and `docs/upgrading.md` entries, commit messages,
issues, PRs and milestones. The section is shared across the StatCat-Suite
repos (GH-58); change it in all three or none.

Write in plain language. State claims directly, in the order the reader
needs them. Use subject-verb-object sentences, concrete nouns, and the
actual number, name, or mechanism instead of an allusion to it.

Follow these rules from Strunk & White:

- Put statements in positive form.
- Use definite, specific, concrete language.
- Omit needless words.

Avoid these constructions everywhere (sentences, headings, titles, lists):

- Contrast by negation: "not X, but Y", "it's not about X, it's about Y",
  "X isn't the problem; Y is". State Y. Mention X only if someone
  actually holds that view.
- Hook clauses that read like half a question: "what X doesn't tell you",
  "the part nobody mentions", "the evidence Y lacks", "why this matters".
  State the fact the clause points at.
- Colon reveals: "The real issue: ...", "Here's the thing: ...",
  "The short version: ...". Drop the setup and write the sentence.
- Punchline structure: ending a sentence or list on a twist, a dramatic
  final item, or a short fragment for emphasis.
- Rhetorical questions that the text then answers.
- Framing work or ideas by what is missing when you can name what is
  present or proposed.

Titles (milestones, issues, PRs, headings):

- Name the deliverable or scope as a plain noun phrase or imperative.
  A reader should know from the title alone what gets merged or decided.
- Use a colon only to separate a component name from the work item
  (e.g. "Query DSL: add DuckDB backend"), never to introduce a hook.

Examples:

```text
Bad:  Conformance evidence: what the green checks do not prove
Good: Conformance: add negative and edge-case test fixtures

Bad:  Query DSL: a second backend, and the evidence the first one lacks
Good: Query DSL: add second backend; add validation tests for SQL backend

Bad:  The green checks tell you less than you'd think.
Good: The green checks only cover valid inputs; there are no tests
      for malformed DSDs or constraint violations.

Bad:  The problem isn't performance — it's correctness.
Good: The cache returns stale codelists after a version bump.

Bad:  Here's what the benchmark doesn't show: cold-start latency.
Good: The benchmark measures warm queries only; cold-start latency
      is untested.
```

Before finishing, reread the output. Rewrite any sentence that delays its
point, contrasts with a claim nobody made, or alludes to a fact instead of
stating it.

## SQL style

- **Quote style follows the prevailing Python SQL convention** (SQLAlchemy,
  psycopg, asyncpg, Django ORM), as sdmxlib's does:
  - Single-line SQL → regular double-quoted `"..."` / `f"..."`.
  - Multi-line SQL → triple-quoted `"""..."""` / `f"""..."""`.
  - The split is on line count, not on length. A 120-character one-liner stays
    in `"..."`; a 30-character two-liner uses `"""..."""`.
  - An earlier version of this file said "always triple-quote". sdmxlib
    dropped that rule, and this file followed (GH-11). Existing single-line
    SQL in `"""..."""` is aligned as the code around it is touched.
- Always use parameterized queries (`$name` style preferred) for values
- Never use f-strings or concatenation to interpolate values into SQL
- For dynamic WHERE clause composition, build a list of clause strings
  and join them; interpolate clause structure with f-strings but
  parameterize all values

## Tooling

- **Package manager**: `uv`. Install instructions (README, docs, CLI and error
  messages) say `uv add <pkg>` first and `pip install <pkg>` second, as the
  fallback. Quote extras: `uv add 'statcatlib[search]'`.
- **Command runner**: `just`
- **Type checker**: `pyrefly`, the only one (GH-7): `preset = "all"` minus a
  counted deny-list in `pyrefly.toml`, over `src` and `tests`. Suppressions are
  `# pyrefly: ignore[kind]` only; its `unused-ignore` reports a dead one.
  ruff, pyrefly and pydoclint are capped in `pyproject.toml`, so a checker
  release reaches the gate only through a PR that bumps it.
- **Linter/formatter**: `ruff`. SLF001 (private-member-access) is off
  suite-wide (GH-67, sdmxlib GH-58): it cannot see package boundaries, so a
  module reading its own package's underscored helpers is flagged at every
  site. sdmxlib measured 40 suppressions and found no defect, and statcatlib's
  51 were the same kind. Do not add `# noqa: SLF001`; the rule is not selected.
- **Domain model**: `attrs`
- **Storage**: `duckdb`
- **Object storage**: `obstore` and `azure-identity` (optional, `statcatlib[blob]`, imported inside functions in `store/blob.py`, `upload.py` and `cli/`)
- **Search**: `lancedb` (optional, BM25 FTS via Tantivy + ANN vector index)
- **HTTP**: `httpx2`, Pydantic's fork of httpx 0.28.1, as sdmxlib uses (GH-188). Tests answer its requests with `HttpMock` (`tests/_http_mock.py`, the `http_mock` fixture).
- **SDMX dependency**: `sdmxlib` (ingest, store, query, editions and the Inventory; the domain model takes only `InternationalString`).
  Every suite library is pre-1.0, so a minor bump may break: `pyproject.toml`
  caps each suite dependency below its next minor (`sdmxlib>=0.106.0,<0.107`),
  and the PR that adopts a new minor raises the cap (GH-67).
- **Testing**: `pytest`
- the `ruff.toml` file will NEVER be changed to fix a linting error. If a fix can't be made ask the user to change it.

## Commands

```bash
just ci                        # the gate: index guard + lint + fmt + docstrings + prose + Any + typecheck + unit and integration tests + stores tier + docs
just typecheck                 # pyrefly over src/ and tests/
just lint                      # ruff check src tests tools
just fmt                       # ruff format + ruff check --fix
just check-docstrings          # Google sections, no RST roles, pydoclint
just check-prose               # no question headings, no banned hook phrases (GH-28)
just check-any                 # the `Any` ratchet (tools/count_any.py)
just check-indexes             # only public PyPI named in tracked files; uv.lock is gitignored
just coverage                  # unit + integration with coverage; fails under 85% (pyproject.toml)
just test-stores               # the `stores` tier: the blob writer, the upload and remote catalogs against Azurite in a container
just test-live                 # the `live` tier: real HTTP calls to SDMX endpoints
```

### `just ci` is the gate, and it runs locally

Hosted CI runs no tests — only `.github/workflows/docs.yml`, which publishes
the docs to GitHub Pages on pushes to main that touch the site's sources (or
by hand from the Actions tab). So nothing merges on a green pipeline; it
merges on a green `just ci`.

The gate selects tests by marker (`-m unit`, then `-m integration`, then `-m
stores` in `tests/stores`), so **every test file needs a `pytestmark`**: a file
without one never runs in `just ci` (GH-8). `live` (network) is the only tier
left out.

Each tier runs on pytest-xdist with `--dist loadfile` (GH-166): unit and
integration on `-n auto` (`XDIST_WORKERS`), stores on `-n 4`
(`XDIST_STORES_WORKERS`). `loadfile` keeps a file on one worker, so a
module-scoped fixture is built once. A test therefore shares nothing with
another file's tests: it writes under `tmp_path` or `tmp_path_factory`, binds
no fixed port, and on the stores tier writes under its own prefix.
`XDIST_WORKERS=0` runs a tier in one process.

The `stores` tier runs Azurite in a container, one per worker, from the image
digest sdmxlib's tier pins. A push therefore needs a container runtime (Docker, or colima with
the docker CLI): with none, the tier fails and names the fix, where sdmxlib's
skips, because the pre-push hook is statcatlib's only gate.

pytest runs with `strict = true` and `filterwarnings = ["error"]`, and no
ignore list. A test that sets up a situation statcatlib warns about asserts
the warning with `pytest.warns(match=...)`; one that only needs the code path
avoids the warning the way a real caller would (e.g. passing `model_name`).

**The pre-push hook is the real gate**: `just hooks-install` points
`core.hooksPath` at `.githooks`, and every `git push` runs `just ci` first.
Bypass with `git push --no-verify`, sparingly and say why.

`just ci` ends with `docs-build`, which is `zensical build --strict`: it fails
on broken links and anchors, where a plain build only warns. A page missing
from the nav builds without a warning, so check a new page's nav entry by
hand.

`core.hooksPath` is per-clone and cannot be set by a commit, so a fresh clone
has no gate until someone runs `just hooks-install`.

### The docs site

Zensical builds the site from `mkdocs.yml`, with mkdocstrings for the API
reference. `mkdocs.yml` carries the StatCat Suite block between its "Suite
configuration" markers, copied from the hub
(github.com/StatCat-Suite/statcat-suite.github.io, `docs/sites.md`), which
also serves the stylesheet and favicon the block names by URL. Change the
block in the hub first, then here; never only here.

`docs/reference/` is generated by mkdocstrings from the docstrings, beside the
hand-written guides in `docs/api/`. The build imports sdmxlib's
`objects.inv` from its site to link sdmxlib types, so `docs-build`, and
therefore `just ci`, needs the network: an inventory that cannot be fetched
fails the strict build.

Designs follow sdmxlib's layout. Current designs and RFCs live in
`docs/design/`, are listed in `docs/design/SITEMAP.md` and appear in the site
nav under "Design". EGM review reports for a design go in
`docs/design/egm/<feature>/`. Superseded specs move to `design/archive/` with a
"Historical" banner; `design/` is outside the site and the prose check.

## Git / GitHub

- git commit/push/merge etc. will NEVER be done without asking.
- the project always uses conventional commits for commit messages.
- Nothing is signed with Claude: commit messages carry no `Co-Authored-By`
  trailer, and PR descriptions, issues and comments carry no "Generated with
  Claude Code" footer. The README's note discloses AI use once for the project.
- The project lives at github.com/StatCat-Suite/statcatlib; use `gh` for the API.
- Releases go through a PR: `just release-1-preview` … `release-5-pypi`.
- Any change that is non trivial (more than a line or 2 change, or some simple CI/justfile change) will be done in a feature branch.

**Issue references.** A bare `#N` or `!N` in the tree, the CHANGELOG, or old
commit messages means GitLab (gitlab.com/pinax-suite/pinax, an archive now,
from when the project was named pinax) and is not rewritten. **Write a GitHub
issue or PR as `GH-N`**, never a bare `#N`: GitHub numbers from 1, so a bare
number would collide with the GitLab one the tree already means.

## SDMX / DCAT glossary

Terms that may be unfamiliar — use these definitions, do not hallucinate
alternative meanings:

| Term                | Definition                                                                                                                                        |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| DCAT                | W3C Data Catalog Vocabulary — RDF vocabulary for describing datasets                                                                              |
| DCAT-AP             | DCAT Application Profile for European data portals                                                                                                |
| StatDCAT-AP         | DCAT-AP extension for statistical datasets — adds dimensions, attributes, quality                                                                 |
| PROV-O              | W3C Provenance Ontology (2013) — OWL ontology for provenance; core concepts: Entity, Activity, Agent; relationships: wasDerivedFrom, wasGeneratedBy, used, wasAssociatedWith; statcatlib adopts the concepts without the RDF runtime |
| Dataset             | A collection of data, published by a single agent                                                                                                 |
| Distribution        | A specific available form of a dataset (CSV file, API endpoint, etc.)                                                                             |
| DataService         | An API endpoint that serves one or more datasets                                                                                                  |
| CatalogRecord       | Metadata about a dataset's entry in the catalog (provenance, dates)                                                                               |
| Catalog             | A collection of dataset descriptions                                                                                                              |
| Agent               | An organization or person responsible for a dataset                                                                                               |
| Facet               | A queryable metadata dimension used for filtering/counting results                                                                                |
| DSD                 | Data Structure Definition (SDMX) — defines dimensions, attributes, measures                                                                       |
| Dataflow            | Published dataset backed by a DSD (SDMX)                                                                                                          |
| Codelist            | Finite set of allowed values for a dimension (SDMX)                                                                                               |
| DuckDB              | Embedded columnar database — catalog storage engine                                                                                               |
| LanceDB             | Embedded vector database with Tantivy FTS — powers BM25 and semantic search                                                                       |
| InternationalString | Multilingual label — reused from sdmxlib as a pure value type                                                                                     |
| URN                 | Uniform Resource Name — used as the stable link identifier between catalog records and SDMX artifacts (analogous to URI in RDF linked data)        |
