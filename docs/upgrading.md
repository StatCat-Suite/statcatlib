# Upgrading

This page lists each breaking change, newest first, with what replaces it.
statcatlib is pre-1.0, so a minor version may break; the
[CHANGELOG](https://github.com/StatCat-Suite/statcatlib/blob/main/CHANGELOG.md)
lists every change.

## 0.29.0: sdmxlib 0.108.0

statcatlib requires `sdmxlib>=0.108.0,<0.109`
([GH-207](https://github.com/StatCat-Suite/statcatlib/issues/207)), so an
install that holds sdmxlib 0.107 upgrades it with statcatlib. The store
schema stays 2.55 and the canonical form stays `"2"`, so an edition sealed
with sdmxlib 0.100.1 or later opens as it is, no product is sealed again and
no search index is rebuilt. The manifest format, the Inventory format, 1.2,
the `statcat` schema, the `statcat` section format and search index format 4
do not change.

sdmxlib 0.108 has no breaking change. It changes `FmrRegistry.submit` and
`sdmxlib.migration`, which statcatlib does not call. `FmrRegistry.submit`
sends a stable version under `replace` when an `append` of the same load
added the artefact at a stable version, and `Applied.expected_for` predicts
the same
([sdmxlib GH-720](https://github.com/StatCat-Suite/sdmxlib/issues/720)). A
plan reads a held version with the message's content as the message's own
([sdmxlib GH-719](https://github.com/StatCat-Suite/sdmxlib/issues/719)).

## 0.28.0: sdmxlib 0.107.0

statcatlib requires `sdmxlib>=0.107.0,<0.108`
([GH-204](https://github.com/StatCat-Suite/statcatlib/issues/204)), so an
install that holds sdmxlib 0.106 upgrades it with statcatlib. The store
schema stays 2.55 and the canonical form stays `"2"`, so an edition sealed
with sdmxlib 0.100.1 or later opens as it is, no product is sealed again and
no search index is rebuilt. The manifest format, the Inventory format, 1.2,
the `statcat` schema, the `statcat` section format and search index format 4
do not change.

sdmxlib 0.107 breaks `sdmxlib.migration`, which statcatlib does not import:
`plan(..., held=)` on `Target.fmr` asks a new question, `fmr.held-version`,
about each version the registry does not hold of an artefact it holds at a
stable version, and `Plan.apply` raises until the question is answered
([sdmxlib GH-714](https://github.com/StatCat-Suite/sdmxlib/issues/714)). Code
that plans a migration beside statcatlib follows
[sdmxlib's upgrading guide](https://statcat-suite.github.io/sdmxlib/upgrading/).

## 0.27.0: sdmxlib 0.106.0

statcatlib requires `sdmxlib>=0.106.0,<0.107`
([GH-201](https://github.com/StatCat-Suite/statcatlib/issues/201)), so an
install that holds sdmxlib 0.105 upgrades it with statcatlib. The store
schema stays 2.55 and the canonical form stays `"2"`, so an edition sealed
with sdmxlib 0.100.1 or later opens as it is, no product is sealed again and
no search index is rebuilt. The manifest format, the Inventory format, 1.2,
the `statcat` schema, the `statcat` section format and search index format 4
do not change.

sdmxlib 0.106 breaks `sdmxlib.migration`, which statcatlib does not call: a
plan for `Target.fmr` and `Applied.expected_for` count an agency as declared
only when `held=` says so
([sdmxlib GH-710](https://github.com/StatCat-Suite/sdmxlib/issues/710)). Code
that calls them beside statcatlib follows
[sdmxlib's upgrading guide](https://statcat-suite.github.io/sdmxlib/upgrading/).

## 0.26.0: sdmxlib 0.105.0

statcatlib requires `sdmxlib>=0.105.0,<0.106`
([GH-198](https://github.com/StatCat-Suite/statcatlib/issues/198)), so an
install that holds sdmxlib 0.100 upgrades it with statcatlib. The store
schema stays 2.55 and the canonical form stays `"2"`, so an edition sealed
with sdmxlib 0.100.3 opens as it is and no product is sealed again. The
manifest format, the Inventory format, 1.2, the `statcat` schema, the
`statcat` section format and search index format 4 do not change.

sdmxlib 0.102, 0.103 and 0.104 break `sdmxlib.migration` and
`FmrRegistry.submit`, which statcatlib does not call. Code that calls them
beside statcatlib follows
[sdmxlib's upgrading guide](https://statcat-suite.github.io/sdmxlib/upgrading/).

## 0.25.0: httpx2 in place of httpx, and the canonical form in each leaf entry

### httpx2 in place of httpx

statcatlib requires `httpx2>=2.16.0` in place of `httpx>=0.28`
([GH-188](https://github.com/StatCat-Suite/statcatlib/issues/188)), as
sdmxlib does, so an install holds one HTTP stack. `httpx2` is Pydantic's fork
of httpx 0.28.1, and its exception classes are separate from httpx's:
`httpx2.HTTPStatusError` is no subclass of `httpx.HTTPError`.
`CkanClient.package_search`, `CkanClient.alternate_languages`,
`CkanClient.field_choices` and `ingest_ckan` now raise
`httpx2.HTTPStatusError` for an HTTP error status, and `httpx2`'s transport
errors, such as `httpx2.ConnectError` and `httpx2.TimeoutException`, for a
failed request. Code that catches `httpx.HTTPError` or
`httpx.HTTPStatusError` around them catches `httpx2.HTTPError` or
`httpx2.HTTPStatusError` instead.

httpx2 verifies TLS against the operating system's trust store on macOS and
Windows, through `truststore`, and against OpenSSL's default CA file or
directory on Linux. httpx 0.28 verified against `certifi`'s bundle.
`SSL_CERT_FILE` and `SSL_CERT_DIR` still name a CA bundle in place of either.

httpx2 logs each request line at INFO to the `httpx2` logger. statcatlib
redacts the SAS signature in that logger's records, and `statcat
build-index` lowers `httpx2` with the encoder libraries' loggers. A handler
or filter configured for the `httpx` logger configures `httpx2` instead.

### sdmxlib 0.100.3 and the canonical form in each leaf entry

statcatlib requires `sdmxlib>=0.100.3,<0.101`. Every leaf entry statcatlib
records carries `canonical_form`, copied from its manifest
([GH-193](https://github.com/StatCat-Suite/statcatlib/issues/193)). The
cross-product rules read an entry's form from that field, and from its store
schema for an entry written before this release, as 0.24.0 did. An edition
sealed by sdmxlib 0.100.0 records form `"1"` at store schema 2.55 in its
manifest, so the rules now compare its entry with the form 1 editions.
`statcat verify-catalog` reports a filled `canonical_form` that differs from
the manifest's. The Inventory format stays 1.2: the field is optional, and
statcatlib 0.24.0 reads an Inventory that holds it. The `statcat` schema, the
`statcat` section format and search index format 4 do not change.

## 0.24.0: sdmxlib 0.100.1, store schema 2.55 and canonical form 2

statcatlib requires `sdmxlib>=0.100.1,<0.101`. sdmxlib 0.100 moves the store
schema from 2.54 to 2.55, so every edition is sealed again with this release,
by the same path as the 0.23.0 upgrade below: a working copy starts from the
product's live 2.54 edition and upgrades its copy, with no sources. sdmxlib
0.100.1 also records every fingerprint at canonical form `"2"`, where 0.96
recorded form `"1"`
([sdmxlib GH-663](https://github.com/StatCat-Suite/sdmxlib/issues/663)). A
component's representation now sits under `"local_representation"` in the
canonical text, so the structure and content fingerprints of every edition
holding a data structure change. The `statcat` schema, the `statcat` section
format, search index format 4 and the Inventory format, 1.2, do not change.

### Stored data

**Fingerprints at different forms are never compared.** A 2.54 edition at
form 1 and its 2.55 edition at form 2 stay live side by side until the 2.54
entries are superseded, and each is compared with editions at its own form
only:

- The cross-product rules compare a data edition with the structure editions
  at its form. A 2.55 data edition whose structure home holds a URN only at
  2.54 is refused under `full-artefacts`, naming both forms.
  `statcat verify-catalog` and `statcat doctor` list a stale edition against
  the home editions at its form.
- The release job's `final` rule passes a final product's 2.55 edition built
  on its 2.54 edition without comparing their content fingerprints, and
  compares the product's later editions with the 2.55 one.

**Seal the structure products again before the data products.** sdmxlib
0.100.1 carries no form 1 `partial_of` into a form 2 manifest. A data working
copy built on a 2.54 edition therefore recomputes each partial's `partial_of`
when it seals: it finds the codelist the partial is cut from in the structure
editions at form 2, and records that codelist's fingerprint. A partial with
no such codelist is a `SealCheckError` naming the URN, and the working copy
stays open; seal its structure product again, then seal the working copy.
`Catalog.seal` seals a batch's structure products first, so one batch of
every product works:

```python
import statcatlib as sc

admin = sc.CatalogAdmin.open(path)
with sc.Catalog.create(path, exist_ok=True) as cat:
    working_copies = [
        cat.product(product_id).working_copy(lifecycle=admin.lifecycle(product_id), embedding_model=model)
        for product_id in admin.products()
    ]
    outcomes = cat.seal(working_copies)
```

A working copy statcatlib 0.23 left unsealed resumes with
`working_copy(resume=True)`. Its store is upgraded in place, and the cuts its
fills recorded at form 1 are recomputed at its seal the same way.

**Upgrade order.**

1. Upgrade the release job and every producer that runs `statcat upload`.
   This release's job folds a 2.55 edition and refuses one at form 1
   (`canonical-form`); statcatlib 0.23's job refuses a 2.55 edition.
2. Seal every product again, structure products before data products, and
   release the new editions. On a server, upload the structure editions
   before the data editions, or in the same release job run. Each product
   then has a live edition at 2.54 and one at 2.55.
3. Upgrade the readers (`EmbargoReader` services and the pods). A reader
   upgraded before its product is sealed again finds no live edition.
4. Once every reader runs 0.24 and the old pod image's rollback window has
   closed, supersede the 2.54 entries:

   ```bash
   statcat admin supersede-schema az://catalogs/stc 2.54 --reason "jdoe: end the 2.54 rollout" --dry-run
   statcat admin supersede-schema az://catalogs/stc 2.54 --reason "jdoe: end the 2.54 rollout"
   ```

### Code beside statcatlib

statcatlib's own calls change with sdmxlib 0.100's rename of a component's
`representation` keyword. Code that calls sdmxlib beside statcatlib meets
these changes, which sdmxlib's
[upgrading page](https://statcat-suite.github.io/sdmxlib/upgrading/) lists in
full:

- A `Dimension`, `Attribute`, `Measure` or `MetadataAttribute` takes its own
  representation as `local_representation=`
  ([sdmxlib GH-622](https://github.com/StatCat-Suite/sdmxlib/issues/622)).
  `representation` is a read-only property that falls back to the concept's
  core representation. A `TimeDimension` and a `MeasureDimension` keep
  `representation`.
- `sl.from_dict` refuses a key that names no field, so a config that says
  `"representation"` for a component raises `TypeError`.
- `check_edition(expect=)` given an edition at another canonical form gives
  one `expect` finding naming both forms. A republish compared with
  `expect=` needs an earlier edition at form 2.
- A spine overwrite from another `source_registry` warns with
  `sl.SdmxWarning` in place of `RuntimeWarning`.
- `sdmxlib.formats.sdmx_json_1_0` is removed; write an availability
  constraint as SDMX-JSON 2.0 or SDMX-ML.

## 0.23.1: sdmxlib 0.96.2 and the supersede of an old store schema

statcatlib requires `sdmxlib>=0.96.2,<0.97`. sdmxlib 0.96.2 adds
`sdmxlib.inventory.supersede_schema` and `supersede_schema_all`, which
`CatalogAdmin.supersede_schema` and `statcat admin supersede-schema` run to
end the 2.52 rollout: step 4 of the 0.23.0 upgrade order below
([GH-182](https://github.com/StatCat-Suite/statcatlib/issues/182)). The
`statcat` schema, the section format, the search index format and the
Inventory format, 1.2, do not change.

## 0.23.0: sdmxlib 0.96.1, every edition sealed again from its 2.52 edition, and search index format 3 refused

statcatlib requires `sdmxlib>=0.96.1,<0.97`. sdmxlib 0.96 moves the store
schema from 2.52 to 2.54, so every edition is sealed again with this release.
sdmxlib 0.96.1 upgrades a copy of a 2.52 store in place, so sealing again
needs no sources. This release no longer opens a search index of format 3.
The `statcat` schema, the `statcat` section format and search index format 4
do not change.

### Stored data

**An edition sealed at 2.52 is not read.** The Inventory records each
edition with the store schema it was sealed at, and a reader sees only the
editions at its own schema. With this release a product whose editions were
all sealed at 2.52 has no live edition: `Product.view` raises
`NoLiveEditionError`, and opening such an edition's store directly with
`sdmxlib.LocalRegistry.edition` raises `sdmxlib.StoreSchemaError`. A reader on
statcatlib 0.22 keeps reading the 2.52 edition, which stays live beside the
new one.

**Seal each product again from its 2.52 edition.** A working copy of a
product with no live edition at 2.54 starts from its live edition at 2.52: it
copies the edition's `metadata.duckdb` and upgrades the copy
(`LocalRegistry.build(previous=..., upgrade=True)`), keeping every row. The
2.52 edition stays as it was sealed. The seal records a live 2.54 edition
whose `previous` is the 2.52 one, beside it. For each product, open a working
copy with the product's lifecycle (`CatalogAdmin.lifecycle`) and its
embedding model (`model` below, `None` for a BM25-only catalog), and seal
them together. `Catalog.products()` lists only products live at 2.54, so take
the list from `CatalogAdmin`:

```python
import statcatlib as sc

admin = sc.CatalogAdmin.open(path)
with sc.Catalog.create(path, exist_ok=True) as cat:
    working_copies = [
        cat.product(product_id).working_copy(lifecycle=admin.lifecycle(product_id), embedding_model=model)
        for product_id in admin.products()
    ]
    outcomes = cat.seal(working_copies)
```

The working copy keeps the 2.52 edition's `index_options`, so the seal
rebuilds the search index with the options the product was indexed with.
Given the model those options name, it reuses every stored vector and
encodes nothing; without a model the index keeps its rows and drops its
vectors. On a server, upload each new edition with `statcat upload`, and the
release job folds and releases it. When the catalog's embargo is on, release
it (`CatalogAdmin.release`). A product whose newest 2.52 edition is
embargoed waits: the new edition is built on the live one, and the release
refuses it once the embargoed edition has superseded that. Release or cancel
the embargoed edition first.

A working copy statcatlib 0.22 left unsealed resumes with
`working_copy(resume=True)`: its store is upgraded in place, since no sealed
edition holds it, and it seals at 2.54 on the 2.52 edition it was started
from.

**Seal structure products before the products whose references they hold.**
A structure edition's references, and a data edition's partials, are checked
against the other structure products' editions at 2.54 only, since sdmxlib
opens no 2.52 store. `Catalog.seal` seals a batch's structure products
before its data products and checks them together; sealed one at a time, seal
each structure product before the products that refer to it. On a server, the
release job's fold checks the structure editions of one run together, so
upload them all before that run.

**Upgrade order.**

1. Upgrade the release job and every producer that runs `statcat upload`.
   This release's job folds a 2.54 edition and refuses a 2.52 structure
   edition, whose store its reference check cannot open; statcatlib 0.22's job
   refuses a 2.54 structure edition for the same reason.
2. Seal every product again, structure products first, and release the new
   editions. Each product then has a live edition at 2.52 and one at 2.54.
3. Upgrade the readers (`EmbargoReader` services and the pods). A reader
   upgraded before its product is sealed again finds no live edition.
   `statcat verify-catalog` on this release checks a 2.52 entry by its
   manifest's SHA-256 and routing fields only.
4. Supersede the 2.52 entries once every reader runs 0.23 and the old pod
   image's rollback window has closed (sharded catalog spec §9.2 step 5).
   `CatalogAdmin.supersede_schema` and `statcat admin supersede-schema`, in
   0.23.1, move each product's live 2.52 edition to
   `superseded` in one Inventory version:

   ```bash
   statcat admin supersede-schema az://catalogs/stc 2.52 --reason "jdoe: end the 2.52 rollout" --dry-run
   statcat admin supersede-schema az://catalogs/stc 2.52 --reason "jdoe: end the 2.52 rollout"
   ```

   A product with no live 2.54 edition is refused and reported, and its 2.52
   edition stays live; seal it again and run the command once more. The
   superseded 2.52 entries then follow the retention: the release job retires
   them after `retire_after` (`prune` on a laptop), and `statcat gc` deletes
   their files. A statcatlib 0.22 reader finds no live edition afterwards,
   and `rollback` cannot make a 2.52 edition live again, since it acts on the
   live edition at 2.54.

The 2.52 entries stay live for statcatlib 0.22 readers until step 4, since
the release job retires only superseded and withdrawn entries.

**Format 3 search indexes are refused.** statcatlib 0.21 and 0.22 opened a
format 3 index, written by statcatlib 0.20 or earlier, for everything but
search. Every edition holding one is at store schema 2.52, so this release
refuses a format 3 index with `IncompatibleCatalogError`, as it refuses any
version it does not read. The seal writes format 4.

### Code beside statcatlib

statcatlib calls none of the functions sdmxlib 0.96 changed. Code that calls
sdmxlib beside statcatlib meets these changes, which sdmxlib's
[upgrading page](https://statcat-suite.github.io/sdmxlib/upgrading/) lists in
full:

- A code, value or component with no name in the requested language is
  labelled in the first language its name holds, and by its id only when it
  has no name ([GH-499](https://github.com/StatCat-Suite/sdmxlib/issues/499)).
- `sl.q.key_value` also returns the values of a metadata constraint's target
  regions. `.filter(sl.q.key_value.region.is_included.is_not_null())` keeps
  the cube regions' values only.
- `parse(..., registry=)` records an artefact a store cannot hold, an
  `AttachmentConstraint`, as refused and stores the rest, where it raised
  `TypeError`.
- `MetadataConstraint`, `ReportingTaxonomy` and `ReportingTaxonomyMap` are
  read and stored ([GH-23](https://github.com/StatCat-Suite/sdmxlib/issues/23),
  [GH-24](https://github.com/StatCat-Suite/sdmxlib/issues/24)).

## 0.21.0: labels carry their language, and search index format 4

This release requires a `lang` on every label, filter and search call, returns
each label as an `sdmxlib.LocalisedString` that carries the tag that answered,
and writes search index format 4, which indexes text under an alternate tag
such as `en-t-fr` in its primary tag's table
([GH-91](https://github.com/StatCat-Suite/statcatlib/issues/91), and the
design [Label lookup](design/label-lookup.md)). The `statcat` schema, the
`statcat` section format and the Inventory do not change, so no catalog is
re-ingested. Each product is re-indexed once.

### Stored data

**Upgrade readers and producers first.** statcatlib 0.20 refuses a version 4
index when it opens a view or a working copy, and its `check_catalog` reports
one. This release opens versions 3 and 4. Upgrade every reader of a catalog
(`EmbargoReader` services, the release job, `statcat verify-catalog` runs,
`statcat upload`) and every producer of a product to this release before any
product seals a version 4 edition. Without lancedb, upload and the release
fold read no `index.json`, so those two run unchanged there.

**Search over a version 3 index raises.** `Product.view` and
`EmbargoReader.view` open a version 3 edition, and every label, facet and
query call works on it. Each search call (`view.search`, every scope's `find`,
`QueryBuilder.search` and `hybrid_search`, `LanceIndex.table_for` and its
search methods) raises `IncompatibleCatalogError`, naming the re-index, until
the product has a version 4 edition. A rollback to a retained version 3
edition behaves the same.

**Re-index each product.** Open a working copy, call `build_index`, seal, and
release the edition when the catalog's embargo is on. The seal rebuilds a
version 3 index even when no row changed, including in a working copy resumed
from 0.20. Pass `model_name` to `build_index` to reuse the stored vectors: a
new edition does not carry `index_options`, so a seal without it encodes every
text again. A BM25-only catalog calls `build_index()` with no model.

A product whose newest edition is embargoed, or which has no live edition,
waits: a working copy starts from the live edition, so a re-index sealed beside
an embargoed edition forks the product. Release or cancel the embargoed edition
first, or let the release job release it, then re-index. This loop re-indexes
every product of a catalog directory, with the lifecycle the Inventory records
for each (`CatalogAdmin.lifecycle`, new in this release):

```python
import statcatlib as sc

catalog = sc.Catalog.create(path, exist_ok=True)
admin = sc.CatalogAdmin.open(path)
waiting = []
for product_id in admin.products():
    states = {e.state for e in admin.editions(product_id)}
    if "embargoed" in states or "live" not in states:
        waiting.append(product_id)  # re-index once it has a live edition and no embargoed one
        continue
    product = catalog.product(product_id)
    lifecycle = admin.lifecycle(product_id)  # "revisable" or "final"
    try:
        wc = product.working_copy(lifecycle=lifecycle)
    except sc.WorkingCopyExistsError:
        # An unsealed working copy exists. Resume it when its changes are
        # meant to ship; otherwise discard it and start again.
        wc = product.working_copy(lifecycle=lifecycle, resume=True)
    wc.build_index(model, model_name="intfloat/multilingual-e5-small")
    edition = wc.seal()
    if admin.embargo:
        # The edition holds the live edition's rows, so releasing it now
        # makes nothing new public.
        admin.release(product_id, edition.edition_id, reason="re-index for statcatlib 0.21")
```

To discard an existing working copy instead of resuming it, call
`product.working_copy(lifecycle=lifecycle, resume=True).discard()`, then
`product.working_copy(lifecycle=lifecycle)`. For one product,
`statcat build-index CATALOG PRODUCT` followed by a seal does the same.

**CKAN text moves.** Text under open.canada.ca's `en-t-fr` and `fr-t-en` moves
into the `en` and `fr` tables at that rebuild, so a search with `lang="en"`
finds it. `index.json` records the pairs as `language_pairs`, and its
`languages` lists primary and unpaired tags only
([the format](catalog-format.md#41-indexjson)).

**`IncompatibleCatalogError` moved** to the private module
`statcatlib._errors`. Import it from `statcatlib`; `statcatlib.store.store`
still re-exports it.

### Behaviour that changes without an error

- **Spatial facet keys.** A coverage with no `uri` is keyed `sha256:` followed
  by the SHA-256 of its whole label map, where it was keyed by its English or
  `und` text. Coverages that differ in any translation get separate keys, so
  `{en: "Ontario"}` and `{en: "Ontario", fr: "Ontario"}` give two facet entries
  where the English key gave one. A coverage's key changes when a later
  edition adds or edits one of its translations. Code that stores facet keys
  maps them again after each such edition. Display a key with
  `view.spatial_labels(lang=...)`.
- **Bulk labels.** A label with none of the requested tags is `None`, and the
  result's `gaps` lists it. Before, the call left it out or put the code ID or
  URN in its place.
- **Search hits.** `hit.lang` is the stored tag of the matched text, so a
  search with `lang="en"` can return a hit with `lang="en-t-fr"`. A code or
  concept held under two tags of one pair appears once. A dataset is indexed
  under each tag its text holds, and no `en` row is added for a dataset with
  no English text.
- **SDMX ingest.** An agency name or a dimension's concept name drops each
  empty or whitespace text; a name with no text left is the entity's ID under
  `zxx`, as an absent name is.

### Caller code

Every `lang` is keyword-only and required. A label call takes a tag or a
sequence of tags (`sc.Langs`), and the first tag the stored text holds
answers; a search takes one tag, and a sequence raises `TypeError`. A malformed
tag raises `sdmxlib.InvalidTagError`. `view.preference(lang="en")` gives a tag
with its language pairs, such as `("en", "en-t-fr")`, to pass as a label
call's `lang`; `view.language_counts()` counts the texts held under each tag.

| 0.20 | 0.21 |
| --- | --- |
| `view.codelist(urn).label("en") -> str` | `view.codelist(urn).label(lang="en") -> LocalisedString \| None`; `None` for an unknown codelist; raises `MissingTranslationError` when the name holds none of the tags |
| `view.codelist(urn).batch_labels(ids, lang=None) -> dict[str, str]`, code ID fallback | `batch_labels(ids, lang="en") -> Labels[str]`; `None` and a `Gap` for an untranslated code; raises `UnknownCodeError` naming every code the codelist does not hold |
| `view.codelists.batch_labels(pairs, lang=None)` | `batch_labels(pairs, lang="en") -> Labels[tuple[str, str]]`, same rules |
| `.lang("fr")` on `view.codelists`, `view.codelist(urn)` and `view.dataset(id).codelists` | removed; pass `lang="fr"` to the terminal |
| `.enrich(...).rows()` on a codelist scope, `label` with an ID or URN fallback | `.enrich(...).rows(lang="en") -> RowList`, with `label` and `label__lang`, `None` and a gap where the name holds none of the tags |
| `view.codelists.filter(text_contains="geo")` | `filter(text_contains="geo", lang="en")` |
| `view.themes[uri].labels("en") -> dict[str, str]` | `labels(lang="en") -> Labels[str]`, every concept, ordered by notation; `rows(lang="en")` gives `label` and `label__lang` |
| `view.agent_labels("en")`, `concept_labels("en")`, `spatial_labels("en")` | `agent_labels(lang="en")` and the others, each `-> Labels[str]` |
| `view.code_map(dataset_id, "en") -> dict[str, dict[str, str]]` | `code_map(dataset_id, lang="en") -> dict[str, Labels[str]]` |
| `view.codes.get(urn)`, `view.concepts.get(urn)`, English first | `get(urn, lang="en")`; raises `MissingTranslationError` when the code's or concept's name holds none of the tags |
| `.select("title", lang="en")` gives `title` | gives `title` and `title__lang`; `.rows()` returns a `RowList` with `gaps` |
| `.scalars("title", lang="en").values()` yields `str` | yields `LocalisedString \| None`; `.values()` returns a `ValueList` with `gaps` |
| `q.has_spatial(label)`, `has_keyword(kw)`, `title_contains(text)`, `description_contains(text)`, defaulting to `"en"` | each takes `lang=`, matched against the first tag the stored map holds |
| `q.has_spatial_uri(uri)` | `q.has_spatial_key(key)`, which takes a URI or a `sha256:` key |
| `view.query(sc.Agent, name=...)` | raises `ValueError`; filter agents by `id` |
| `view.search(text)`, `datasets.find`, `codes.find`, `concepts.find`, `reference_metadata.find`, `QueryBuilder.search`, `hybrid_search`, `lang="en"` by default | `lang=` required, one tag |
| `Hit.lang` defaulting to `"en"` | the stored tag of the matched row; `SearchResult.langs` maps each identifier of a `QueryBuilder` search to it |
| `CodeHit.code_label: str`, `dimension_label: str`, `text` | `code_label: LocalisedString`, `dimension_label: LocalisedString \| None`, `document` |
| `ConceptHit.name: str`, `description: str`, `text` | `name` and `description` as `LocalisedString \| None`, `document` |
| `ReferenceMetadataHit.text` | `document` |
| `LanceIndex.bm25_search`, `search -> list[tuple[str, float]]` | `-> list[tuple[str, float, str]]`, the third item the row's tag |

Read a label's text as `.text` and its tag as `.lang`. Catch
`MissingTranslationError` and `UnknownCodeError` by name: both are `KeyError`s,
so `except KeyError` catches both. `json.dumps` and `msgspec.json.encode`
both refuse a `Labels`: encode `dict(labels)` with `msgspec.json.encode`, which
writes each `LocalisedString` as `{"text": …, "lang": …}`. For one label,
`msgspec.structs.asdict(label)` gives that dict. New names in `statcatlib`: `Langs`, `Labels`, `RowList`,
`ValueList`, `Gap`, `MissingTranslationError`, `UnknownCodeError`, and
sdmxlib's `LocalisedString`, `MissingTagError` and `InvalidTagError`.

## 0.20.0: sdmxlib 0.89, and the seal keeps the index `build_index` built

statcatlib requires `sdmxlib>=0.89,<0.90`. No catalog is rebuilt, and no statcatlib
call changes. statcatlib calls none of the functions sdmxlib 0.89 changed, so a catalog
built or sealed with this release holds the same rows as before.

Code that calls sdmxlib beside statcatlib meets sdmxlib 0.89's breaking change
([GH-392](https://github.com/StatCat-Suite/sdmxlib/issues/392)).
`sdmxlib.builders.build_dataflow_constraint` and `build_component_availability` give
the time dimension as a `KeyValue` whose `time_range` runs from the earliest period's
start to the latest period's end, zoneless, with empty `values`; pass
`time_dimension="values"` to keep the list of periods. The SDMX-JSON writers write a
zoneless time range as given, and the SDMX-JSON data writers give `start` and `end` to
reporting periods such as `2021-A1` and `2021-M06`. sdmxlib's
[upgrading page](https://statcat-suite.github.io/sdmxlib/upgrading/#the-availability-builders-give-the-time-dimension-as-a-range)
lists the cases that keep the list of periods.

`wc.seal()` keeps the search index when no row of the edition changed since the last
`wc.build_index()`, and seals it without encoding any text again
([GH-108](https://github.com/StatCat-Suite/statcatlib/issues/108)). This holds in a
later process too, such as a seal after `statcat build-index`. `build_index` records
its options, all but `embedding_model` and `progress`, in the working copy's
`statcat._meta.index_options`. When a row changed, a seal in the same process repeats
the last `build_index` call, and a seal in a later process rebuilds with the recorded
options and the encoder given to `working_copy(embedding_model=)`. Before this release,
a seal in a later process rebuilt the index with the default options. To seal an index
with embeddings after `statcat build-index`, either change no row before the seal, or
open the working copy with `embedding_model=`
([`build_index`](api/store.md#build_index)).

## 0.19.0: `statcat admin create`

No call changes, and no catalog is rebuilt. `statcat admin create AZ_URL` creates a
catalog in Azure Blob Storage: it writes `catalog.json` with a new `catalog_id` and
`restore_epoch` 0, and prints the `catalog_id`. `CatalogAdmin.create(location)` is
the library call, and `CatalogAdmin.catalog_id` reads the id
([Creating a catalog](api/admin.md#creating-a-catalog)). It replaces the Python call
`InventoryWriter(BlobInventoryStorage(location)).write_catalog_json()` as the step
before a new catalog's first `statcat upload`; that call still works.

The command takes an `az://` URL only. `Catalog.create(path)` creates a local
catalog, as before. A new catalog holds no embargo setting, and the release job's
first fold writes Inventory version 1 with the embargo off.

## 0.18.0: `statcat release`, the release job

No call changes, and no catalog is rebuilt. This release adds the release job for a
catalog in Azure Blob Storage: `statcat release AZ_URL --config FILE [--dry-run]`,
`statcatlib.release.ReleaseJob` and the access precondition in `statcatlib.access`.
[The release job](api/release.md) describes a run, its rules and the runbook for each
event.

A deployment that uploads editions now needs the job on a schedule: an uploaded
edition stays in `pending/` until a run folds it, and stays `embargoed` until a run
after its `release_at` releases it. Three things to set up before the first run:

- **`[access]` in the jobs configuration.** `statcat release` exits 1 without it.
  Its `container` and `storage_account` must name the catalog's own, its `allowlist`
  every principal that holds a blob-read role on the container, and its `sentinels`
  one known role assignment at each scope above the account
  ([The jobs configuration](api/jobs.md#access)).
- **The access-check role.** The release identity needs one custom role at the
  storage account with `Microsoft.Authorization/roleAssignments/read` and
  `Microsoft.Authorization/roleDefinitions/read`. Without it every automatic release
  is skipped with `access.unchecked`, and `statcat admin release` still publishes
  ([The access precondition](api/release.md#the-access-precondition)).
- **Editions of new products sealed with 0.17 or later.** The fold records a product
  the Inventory does not record yet with the `lifecycle` its edition's `statcat`
  section names, and refuses an edition that names none with the rule `lifecycle`.
  Seal such an edition again with statcatlib 0.17 or later.

The Inventory root's `statcat` section gains `release`, the refusals of the newest
release job run ([the format](catalog-format.md#12-the-inventory-roots-statcat-section)).
`format_version` stays `"3"`. A reader ignores a key it does not know, so an older
statcatlib reads such a root, and `Catalog.description` is unchanged.

While the catalog's embargo is on, the release job releases nothing. A catalog in
object storage therefore runs with the embargo off, and `statcat admin embargo <url>
on` stops automatic releases. On a local catalog the embargo keeps its meaning: a
seal records its edition `embargoed`.

The release job refuses a catalog that has opted in to expiry (`catalog.json` 2.x)
and exits 1, as every writer in this release does.

## 0.17.0: artefact records in every leaf entry, the section's `lifecycle`, `CatalogAdmin` on object storage, `statcat gc` and `EmbargoReader`, on sdmxlib 0.88

statcatlib requires `sdmxlib>=0.88,<0.89`. No catalog is rebuilt. sdmxlib 0.88's
`read_manifest` and `decode_manifest` raise `sdmxlib.edition.ManifestError` for a
manifest that could name a file outside its edition (StatCat-Suite/sdmxlib#380): a
`files` path that is absolute or has an empty, `.` or `..` segment, a backslash or a
NUL, or an `edition` entry that lists `manifest.json`. A seal writes plain relative
paths, so every sealed edition still decodes. statcatlib's upload and pull refused
these paths already; sdmxlib now refuses them first, and nothing is read from or
written to the store, as before. `upload_edition` raises `ManifestError` in place of
`UploadCheckError`, so `statcat upload` still exits 1 and prints `ERROR <message>` in
place of `FAIL <file>: <detail>`. Pulling an edition from object storage still raises
`IncompatibleCatalogError`, with sdmxlib's message.

Every leaf entry a seal, a batched seal or the journal repair records now carries
`artefacts`, its manifest's artefact records, for data editions as well as structure
editions. A data entry with ten records grows from about 665 to about 2,600 bytes. An
entry recorded earlier keeps no records until its product records again. The
cross-product rules read another product's filled entry from its leaf, and read the
manifest of the incoming edition and of each unfilled entry, so a seal on a catalog
recorded with this release reads one manifest. `statcat verify-catalog` checks a data
entry's records against its manifest, as it checks a structure entry's.

The seal writes the product's lifecycle into the manifest's `statcat` section as
`lifecycle` (`"final"` or `"revisable"`). The section format stays `3`, and
`check_catalog` refuses another value. Phase 5's release job records a product the
Inventory does not record yet with that lifecycle, so an edition of a new product
sealed with 0.16 or earlier is refused there; seal it again with this release.
[The catalog format](catalog-format.md#31-versions) lists the rule.

`statcatlib.bundle.catalog_section(store, *, kind="data", lifecycle)` takes the
lifecycle as a required keyword.

An `InventoryWriter` over object storage reads each incoming manifest through the
storage (`cross_product.ManifestArtefacts(storage.read)`), so a `commit` with an entry
that becomes live or embargoed runs the cross-product rules in place of raising
`NotImplementedError`. A missing manifest raises `sdmxlib.edition.ManifestError`.
`cross_product.ManifestArtefacts` takes a catalog directory or an
`sdmxlib.inventory.Fetch`.

`CatalogAdmin.open(path, *, actor=None, clock=None)` takes a `BlobLocation`, so
`release`, `cancel`, `rollback`, `set_embargo`, `describe`, `editions` and the new
`advance_current` run on a catalog in object storage. A call that relied on
`CatalogAdmin.open(BlobLocation(...))` raising `TypeError` now opens the catalog.
`actor=` and `clock=` apply to a `BlobLocation` only, and raise `TypeError` with a
catalog directory. `CatalogAdmin.prune` raises `TypeError` on a catalog in object
storage, naming `statcat gc` and the release job; it runs on a catalog directory as
before. [Catalog administration](api/admin.md#catalogs-in-object-storage) describes it.

Each `CatalogAdmin` change reads the storage's clock once, through
`InventoryStorage.now()`, and the rule and the root record that time. On local disk
that is this machine's clock, as before; in object storage it is the storage clock.
A test that moved the clock of `release`, `cancel` or `rollback` by patching
`statcatlib.admin.datetime` patches the storage's `now` in its place; `prune`
still reads `statcatlib.admin.datetime`.

`InventoryWriter.commit(change, ...)` writes nothing and returns `None` when
`change` returns `None`, and a `Change` gains `now`, the version's time, which
`commit` passes to `try_commit(now=)`. A `change` typed to return a `Change` keeps
`commit`'s `Root` return type. A `try_commit` replacement in a test takes the `now=`
keyword. `statcatlib.store.inventory.retire_change(full, cutoff, *, now, artefacts,
skipped=())` builds the `retire` version that `prune` writes, and
`InventoryWriter.advance_current()` moves `CURRENT` forward to the newest root.

The CLI gains `statcat advance-current URL` and `statcat admin` (`editions`,
`release`, `cancel`, `rollback`, `embargo`), over a catalog directory or `az://`.
`statcatlib.jobs` reads and checks the jobs configuration both server jobs will read
([The jobs configuration](api/jobs.md)).

`statcat gc AZ_URL --config FILE` is the GC job on a catalog in Azure Blob Storage, and
`statcatlib.gc.collect_garbage` its library call. It deletes retired edition
directories, unreferenced `data/` files and old `pending/` registrations, writes no
Inventory version, and prints its deletion log as JSON lines on standard output
([The GC job](api/gc.md)). Nothing on a local catalog changes: `statcat prune` still
prunes a catalog directory. `statcatlib.jobs.decode_registration(path, raw)` reads a
`pending/` registration as the release job's fold and GC read it.

`statcatlib.EmbargoReader.open(path)` opens a catalog directory or a `BlobLocation` to
read its editions in every state, for statcat-serve's preview and pre-materialisation.
`editions(*, states=("embargoed",))` lists entries as `EditionEntry` values, and
`view(product_id, edition_id)` opens an embargoed or live edition as an `EditionView`,
with `Product.view`'s checks; a superseded or withdrawn edition raises `ValueError`. Over
object storage it keeps receive stamps in `<cache_dir>/<catalog_id>/embargo-verified/`,
and its `cache_dir` holds embargoed bytes, so give it one of its own ([Embargo
reader](api/embargo.md)). No attribute of `Catalog`, `Product` or `EditionView` returns
one, and nothing a public reader calls changes.

## 0.16.1: `statcat upload` refuses more `obstore` variables

`statcat upload` exits 2 when `AZURE_STORAGE_USE_EMULATOR`,
`AZURE_USE_FABRIC_ENDPOINT`, `AZURE_SKIP_SIGNATURE` or `AZURE_STORAGE_ENCRYPTION_KEY`
is set, even to `false` or an empty value. Each sends the writes to another host, unsigned
or under a customer-provided key that the digest read omits. Unset them in the publish
job's environment.

The command also refuses a refused variable spelled `AZURE_` and then any case, such as
`AZURE_storage_endpoint`, since `obstore` reads that spelling. 0.16.0 accepted it. [Object
storage](api/blob.md#the-command) lists the refused variables.

## 0.16.0: on sdmxlib 0.87

statcatlib requires `sdmxlib>=0.87,<0.88`. No catalog is rebuilt.

sdmxlib's reader now fetches leaves on worker threads, up to 64 at once, for
`Catalog.products()`, and for the cross-product rules, `statcat verify-catalog`
and `statcat doctor`. An `InventoryStorage` of your own must have a `read` that is safe
to call from several threads, and it does not see the caller's thread-locals or
context variables. sdmxlib's
[upgrading guide](https://statcat-suite.github.io/sdmxlib/upgrading/) describes the
change.

## 0.15.0: the `blob` extra, the Inventory writer on object storage, `statcat upload` and remote catalogs, on sdmxlib 0.86

statcatlib requires `sdmxlib>=0.86,<0.87`. sdmxlib's
[upgrading guide](https://statcat-suite.github.io/sdmxlib/upgrading/) lists its own
changes. No catalog is rebuilt.

A local catalog keeps its files, its writer and its checks. The new `statcatlib[blob]` extra (`uv add 'statcatlib[blob]'`, or
`pip install 'statcatlib[blob]'`) adds `obstore`, `azure-identity`, `typer` and
`rich`, and `statcatlib.BlobLocation`, `statcatlib.TokenIdentity` and
`statcatlib.store.blob` give an `InventoryWriter` a catalog in object storage.
[Object storage](api/store.md#the-inventory-on-object-storage) describes it.

`InventoryWriter` takes a directory or an `InventoryStorage`. `InventoryWriter.root`
raises `TypeError` on a catalog in object storage, and `InventoryWriter.storage`
returns the storage on either kind.

The `lifecycle` refusal from `working_copy()` now says that a product keeps the
lifecycle it was first recorded with.

`just ci` gains the `stores` tier, so a push from a clone needs a container
runtime.

`statcat upload EDITION_DIR AZ_URL [--release-at TIME]` and
`statcatlib.upload_edition` copy a sealed edition to a catalog in Azure Blob Storage
and register it in `pending/`, where it waits for Phase 5's fold. [Object
storage](api/blob.md) describes them. They are Azure-only, and the real-account
checklist on that page has not run.

`Catalog.open` also takes a `BlobLocation`, and reads a catalog in object storage,
pulling each viewed live edition's catalog files to its `cache_dir`. [Reading a
catalog](api/blob.md#reading-a-catalog) describes it. `Catalog.open("az://...")` with a
string raises `ValueError`, where it raised `FileNotFoundError`, and `Catalog.create`
raises `TypeError` for a `BlobLocation`.

`check_catalog`, on an install with no `lancedb`, now reports a finding for an edition
with a search index, where it raised `ModuleNotFoundError`. The new
`bundle.check_catalog_no_index` runs the section's other checks.

## 0.14.0: Inventory history fields, on sdmxlib 0.85

statcatlib requires `sdmxlib>=0.85,<0.86`. sdmxlib's
[upgrading guide](https://statcat-suite.github.io/sdmxlib/upgrading/) lists
its own changes. No catalog is rebuilt: a 0.13 catalog opens and seals under
0.14, and its next version carries the history fields. The Inventory format
becomes 1.2, which every reader of an Inventory 1.x reads. The store schema, the
manifest, the `statcat` schema, the `statcat` section format and the search
index manifest stay as they were.

`InventoryWriter` writes `previous_root_sha256` and `changes` in every root,
computed from root `seq - 1` and its leaves. Nothing expires yet.

Two commits that used to land are now refused with the new
`InventoryWriteRefusedError`, a subclass of `sdmxlib.inventory.InventoryError`
exported from `statcatlib`:

- A base version whose `created_at` is more than 5 minutes ahead of this
  machine's clock. The message names the base version's time and this
  machine's. Fix the clock that is wrong. A clock behind by less than that
  writes the base version's time plus 1 ms.
- A `catalog.json` at format 2.x, which marks a catalog opted in to expiry.
  A later statcatlib writes to it. Readers, `Catalog.open`, `CatalogAdmin.open`
  and `statcat verify-catalog` still read it.

`WorkingCopy.seal` raises it before it writes anything, and leaves the working
copy open. Raised at the record, it keeps the journal entry for a later
`working_copy()`, as `InventoryContentionError` does. `Catalog.seal` reports it
in `SealOutcomes.refused`, and `statcat prune` prints it and exits 1. Code that
catches `InventoryRuleError` around a commit also needs to catch it.

`InventoryWriter.try_commit` takes `built_from=` and `now=`, and `Change` takes
`built_from`, for a correction built from an older version.
`InventoryWriter.check_writable(base)` runs the two refusals alone.

### Routing fields

Each edition a seal or the journal repair records carries `dataflows` and
`pull_bytes`, from `sdmxlib.inventory.routing_fields`, and a structure edition
also carries `artefacts`. An entry an earlier statcatlib recorded keeps none
of them, and readers fall back to its manifest. A release, a rollback and a
reinstate keep what the entry holds.

`statcat verify-catalog` reports a filled field that differs from the
manifest as `FAIL inventory/leaves/<sha256>.json: ...`, and skips an entry
without the fields.

`statcatlib.store.cross_product.manifest_records` is gone. Import
`sdmxlib.inventory.manifest_records`, which is the same function.

## 0.13.0: structure products, on sdmxlib 0.84

statcatlib requires `sdmxlib>=0.84,<0.85`. sdmxlib's
[upgrading guide](https://statcat-suite.github.io/sdmxlib/upgrading/) lists
its own changes. No catalog is rebuilt: the store schema stays 2.52, the
manifest 3.0, the Inventory 1.0, the `statcat` schema 2.2, the `statcat`
section format 3 and the search index manifest 3. A 0.12 catalog opens and
seals under 0.13.

### Structure products

A product is now a data product or a structure product
([Structure products](api/store.md#structure-products)):

- `Product.working_copy(kind=...)` takes `"data"` or `"structure"`. The
  default, `None`, takes the kind the product is recorded with, or `"data"`
  for a new product, so existing calls are unchanged. `WorkingCopy.kind`
  returns it.
- `WorkingCopy.fill_structures(source, *, families, agency, ids, artefacts)`
  copies full artefacts into a structure product's working copy, through
  `sdmxlib.edition.fill_structures`.
- A product reopened with the other kind raises `InventoryRuleError` with
  `rule="kind"` before anything is built, as one reopened with another
  lifecycle does with `rule="lifecycle"`.
- A structure working copy holding a dataflow, a binding or a partial fails
  its seal with `SealCheckError`, and `check_catalog` reports each one in a
  sealed structure edition.
- A structure edition's seal runs `sdmxlib.edition.check_edition` at
  `publish` against the catalog's other structure products before the
  Inventory commit. A finding raises the new `EditionCheckError` (exported
  from `statcatlib`) and leaves the sealed edition unrecorded. In
  `Catalog.seal` the product goes to `SealOutcomes.refused`. The journal
  repair runs the same check, and clears a failing edition's entry with a
  WARNING.
- `Catalog.seal` seals and checks the batch's structure products before its
  data products, and drops a structure edition whose publish check was given
  a batch edition that was not recorded.
- `statcatlib.bundle.catalog_section(store, *, kind="data")` takes the kind
  it writes.

### Partials in data products

- `WorkingCopy.fill_dataflows(source, dataflows, *, observations, partials)`
  fills a data product's working copy through
  `sdmxlib.edition.fill_edition`, cutting each codelist to a partial, and
  keeps the map of cuts in `statcat._meta.partial_of`
  ([Partials in data products](api/store.md#partials-in-data-products)).
  The seal passes it to sdmxlib as `partial_of`, also after
  `working_copy(resume=True)` in another process.
- `ingest_dataflows(wc, source, dataflows, *, observations, partials,
  publisher, themes)`, exported from `statcatlib`, fills through
  `fill_dataflows` and stores a dataset per dataflow. `ingest_sdmx` still
  copies an in-memory registry whole.
- The seal of an edition whose partials record a `partial_of` runs the
  publish check with every structure product's live and embargoed editions,
  and raises `EditionCheckError` for a partial that matches none of them or
  holds a code its full codelist lacks, and for a partial in a catalog with
  no structure edition. A data edition with no partial seals as in 0.12.
- The seal refuses, with `SealCheckError`, a working copy whose
  `fill_dataflows` stopped before it recorded its cuts, and one holding a
  partial cut outside `fill_dataflows` (a direct `fill_edition` on
  `wc.registry`) that would carry the previous edition's `partial_of`.
- `statcatlib.testing` gains the CODR generator: `CodrShape`,
  `STRUCTURE_PRODUCTS`, `CODR_AGENCY`, `codr_structures` and `codr_product`.

### The cross-product rules

The Inventory writer now refuses a version that breaks specification §6.5
item 4, 7 or 8 for an edition entering `live` or `embargoed`, with the new
`CrossProductRuleError` (exported from `statcatlib`, a subclass of
`InventoryRuleError`). It names the rule, the item, the URN and the editions
compared, and nothing is written
([The cross-product rules](catalog-format.md#33-the-cross-product-rules)):

- `rule="full-artefacts"` (item 4): a data edition's full artefact that a
  structure product holds differs from every live or embargoed edition of
  that structure home; a partial's `partial_of` matches none; a cut codelist
  has no structure home; or a full artefact no structure product holds, such
  as a DSD two data products share, differs from another data product's live
  copy when it enters `live`.
- `rule="structure-home"` (item 7): a structure edition entering `live`
  holds a full artefact another structure product holds live.
- `rule="publish-order"` (item 8): a data edition entering `live` holds a
  partial or a full artefact whose fingerprint only an embargoed structure
  edition holds; release that structure edition first.

The rules run in every seal, `Catalog.seal`, `CatalogAdmin.release` and
`CatalogAdmin.rollback`. The seal checks them before sdmxlib's seal, so a
refusal there leaves the working copy open; a refusal at the record, after
another writer changed the head, leaves the sealed edition unrecorded.
`Catalog.seal` checks the batch together, so data products that change a
shared full artefact with no structure home pass when they seal in one
batch. `CatalogAdmin.release` releases one product per call, so under
embargo such a change cannot go live until the embargo is off and the
products are sealed in one batch.

What changes for existing code:

- A data product filled with `fill_dataflows` or `ingest_dataflows` needs a
  structure product holding each codelist it cuts, or `partials=False`.
- Two data products holding one URN with different content (two copies of a
  DSD or a codelist, from `ingest_sdmx` included) can no longer both be live:
  the second seal raises `CrossProductRuleError`.
- `InventoryWriter(root, *, artefacts=None)` reads each live and embargoed
  edition's `manifest.json` for the rules, and raises
  `sdmxlib.edition.ManifestError` for one it cannot read or whose SHA-256
  differs from the Inventory's. Code that commits leaves naming editions
  with no manifest on disk passes an `artefacts` reader.
- `InventoryRuleError.rule` also takes `"full-artefacts"`,
  `"structure-home"` and `"publish-order"`.

A structure edit is accepted while data editions hold the old copy. Those
data editions are **stale**: a stale live edition keeps serving until its
product is republished, and a stale embargoed edition is refused at release.
`statcat verify-catalog` prints each as a `STALE` line
(`VerifyReport.stale`, of `statcatlib.diagnostics.StaleEdition`) without
counting it as a finding, and `statcat doctor` reports it under
`stale data editions`. `statcat doctor` also warns, under `partials with no
structure home`, about each data edition holding a partial whose URN no
structure edition holds full any more; item 4 refuses its release.
`verify-catalog` also checks each data edition's
partials against the structure editions they were cut from, and each
structure edition's references in the other structure products' live and
embargoed editions. `CatalogAdmin.prune` keeps a structure edition that a
live or embargoed data edition's `partial_of` cites.

The journal repair is catalog-wide: a product's next `working_copy()`
records every product's sealed, unrecorded editions in one version,
leaving out the products of a running `Catalog.seal` and a product whose
first edition has no leaf yet.

Write a catalog that holds a structure product with statcatlib 0.13 only. A
0.12 writer records every edition as `kind: "data"`, so sdmxlib refuses its
record of a structure product's edition after the seal, and the edition stays
unrecorded; it also applies none of the cross-product rules.

## 0.12.0: catalogs of products and editions, on sdmxlib 0.81

statcatlib requires `sdmxlib>=0.81.0,<0.82`. sdmxlib's
[upgrading guide](https://statcat-suite.github.io/sdmxlib/upgrading/) lists
its own breaking changes from 0.73 to 0.81; the ones below are those a
statcatlib user sees.

Serve a 0.12 catalog with sdmxlib-rest 0.9.0 or later, which reads editions
and requires sdmxlib 0.81. Earlier sdmxlib-rest releases cannot read it.
sdmxlib 0.81 adds the Inventory event kind `describe`, which
`CatalogAdmin.describe` writes; sdmxlib 0.80 and older readers skip a
`describe` version and stay on the version before it, so upgrade every other
reader of a catalog to sdmxlib 0.81 before you describe it.

A catalog is now a directory of products, each a chain of immutable
editions, with an Inventory that records which edition of each product is
live ([Catalog format](catalog-format.md)). statcatlib 0.12 refuses every
0.11 catalog and 0.72 bundle, and there is no migrator: rebuild each catalog
by re-ingesting it.

### Rebuild every catalog by re-ingesting

sdmxlib 0.80 stores SDMX structure at store schema 2.52, and statcatlib 0.11
wrote 2.48; the layout changed too. `Catalog.open` and `Catalog.create`
refuse a directory holding a 0.11 catalog (a root-level `meta.duckdb`), a
0.72 bundle (`bundle.manifest.json`), or other files, with
`IncompatibleCatalogError`, and change nothing in it. To rebuild:

1. Create a catalog in a new, empty directory:
   `cat = Catalog.create("~/stats")`.
2. For each product, start a working copy and ingest into it as before:
   `wc = cat.product("14100287").working_copy()`, then
   `ingest_sdmx(wc, registry)`, `ingest_data(wc, rest_registry, identifier)`,
   `ingest_ckan(wc, base_url)` or `wc.put(...)`.
3. Optionally call `wc.build_index(...)` with the options your index needs;
   the seal rebuilds the index with the same arguments.
4. `wc.seal()`. The edition is recorded live.
5. Read it with `Catalog.open("~/stats").product("14100287").view()`.

### The catalog API

| 0.11 | 0.12 |
| --- | --- |
| `Catalog(path)`, `Catalog(path).open()` | `Catalog.create(path)` creates a catalog, `Catalog.create(path, exist_ok=True)` reopens one for writing, `Catalog.open(path)` opens one read-only. `Catalog(...)` raises `TypeError` naming these. |
| `Catalog()`, `Catalog(":memory:")` | `statcatlib.testing.temporary_catalog()`, a catalog in a temporary directory |
| `Catalog(path, read_only=True)` | `Catalog.open(path)`; every view is read-only |
| `Catalog.from_connection(conn)` | none; a catalog owns its storage |
| `cat.put`, `put_concept`, `add_lineage`, `add_language_alternates`, `bulk_load`, `transaction`, `build_index` | the same methods on `cat.product(id).working_copy()` |
| `cat.registry` for writes (`ingest`, `add`), `cat.data.write_observations` | `wc.registry`, the working copy's writable `LocalRegistry`; `wc.registry.write_observations` |
| `cat.get`, `query`, `search`, `facets`, the scopes, `code_map`, `metadata_for`, `index_layout` and every other read | the same methods on an `EditionView`: `wc.view()`, or `Catalog.open(path).product(id).view()`. On a `Catalog`, each raises `AttributeError` naming `product(id).view()`. |
| `cat.registry` for reads (`get`, `query`, `obs`) | `view.registry` |
| `Catalog(path, embedding_model=m, document_prefix=..., query_prefix=...)` | `product.working_copy(embedding_model=m, ...)` to build, `product.view(embedding_model=m, query_prefix=...)` to search |
| `cat.connection`, `cat.cursor`, `cat.bundle_dir`, `cat.uri`, `cat.data` | none: callers reach storage only through the API |
| `ingest_sdmx(cat, ...)`, `ingest_sdmx_registry`, `ingest_data`, `ingest_ckan` | the same, given a `WorkingCopy`; given an `EditionView` they raise `TypeError` naming `working_copy()` |
| `statcat build-index BUNDLE` | `statcat build-index CATALOG PRODUCT`, which indexes the product's unsealed working copy |
| `statcatlib.testing.synthetic_catalog(path, shape, *, seed=0, index=True)` returning a `SyntheticCatalog` | `synthetic_catalog(path, shape, *, product_id="synthetic", seed=0)`, which creates the catalog, seals one edition and returns the `Edition` |
| `statcatlib.bundle.catalog_section(cat)` | `WorkingCopy.seal` writes the section (format 3); `catalog_section` takes the private store |
| `STATCAT_SECTION_FORMAT` 2 | 3, which adds `kind`; `check_catalog` refuses format 2 |
| `search/index.json` version 2, tables `search_<lang>__<generation>` | version 3, tables `search_<lang>__<edition_id without hyphens>`; version 2 is refused |

New names: `Catalog`, `CatalogAdmin`, `Product`, `Edition`, `EditionView`, `WorkingCopy`,
the module `statcatlib.checks` (seal checks, such as `checks.conf_status()`),
and the errors `NoLiveEditionError`, `WorkingCopyExistsError`,
`WorkingCopyClosedError`, `SealCheckError`, `JournalError`,
`InventoryRuleError`, `NonFastForwardError`, `InventoryConflictError` and
`InventoryContentionError`.

### What a seal does

- A product has one working copy at a time. A second `working_copy()`
  raises `WorkingCopyExistsError`; `working_copy(resume=True)` reopens the
  unsealed edition, and `discard()` deletes it. `close()` leaves it unsealed
  for a later resume.
- `wc.seal()` rebuilds the BM25 search index from the edition's rows when
  `statcatlib[search]` is installed, writes the manifest, and records the
  edition `live` in a new Inventory version, superseding the edition it was
  built on. After a seal or a discard, every method on the working copy and
  its views raises `WorkingCopyClosedError`.
- A working copy built on an edition that is no longer live is refused at
  seal with `NonFastForwardError`. Discard it and start from the live one.
- `add_language_alternates` and the CKAN `language` list store tags lowercase,
  as `sdmxlib.normalize_tag` spells them.

### Checking a catalog and reporting on it

Two new commands only read a catalog
([Catalog administration](api/admin.md)):

- `statcat verify-catalog CATALOG` checks the Inventory and every edition it
  records, `data/` files included. It exits 0 when clean, 1 on a finding,
  naming the file, and 2 when the catalog cannot be read.
- `statcat doctor CATALOG` reports a synced-folder path, unsealed editions,
  seal journal entries, sealed editions no Inventory version names, and files
  a writer left in `inventory/`. It writes nothing.

### Rollback, embargo, the catalog description and prune

`CatalogAdmin.open(path)` makes the operational changes to a catalog
([Catalog administration](api/admin.md)). Each takes a `reason` and writes
one Inventory version:

- `rollback(product, reason=...)` withdraws the live edition and makes the
  edition it superseded live again. `Product.rollback` raises
  `AttributeError` naming it.
- `set_embargo(on=True, reason=...)` makes later seals record their editions
  `embargoed`; `release(product, edition, reason=...)` makes one live, and
  `cancel(product, edition, reason=...)` withdraws it. `release` uses the
  local clock.
- `describe(description, reason=...)` records a `CatalogDescription`'s
  catalog-level fields, which `Catalog.description` returns.
- `editions(product)` lists every edition in every state.
- `prune(older_than=timedelta(days=30), reason=...)` retires superseded and
  withdrawn editions older than the window, deletes the directories of
  editions tombstoned for longer, and deletes `data/` files no manifest
  lists. It skips a product with a working copy or a seal journal entry. It
  is a dry run unless `dry_run=False`; `statcat prune CATALOG --older-than
  DAYS --reason TEXT --apply` runs it from the command line.

### The bundle API and the data-path policies are removed

| Removed | Replacement |
| --- | --- |
| `open_bundle`, `inspect_bundle` | `Catalog.open(path).product(id).view()` |
| `Embedded`, `Colocated`, `At`, `Auto`, `BundleInfo`, `BundleDataPathError` | none; an edition reads its data files from its product's `data/` |
| `read_current_data_path`, `normalize_lake_data_path` | none |
| `statcatlib.bundle.publish_bundle` | `WorkingCopy.seal` |
| `statcatlib.bundle.check_bundle` | `sdmxlib.edition.check_edition(path, at=..., extensions={"statcat": check_catalog})` on an edition directory |
| `statcat bundle check` | `statcat verify-catalog CATALOG`, which checks every edition the Inventory records; `sdmxlib edition check` checks one edition directory |
| `statcat bundle explain`, `rebind`, `attach-cmd` | `sdmxlib edition copy` and `files`; `rebind` has no replacement, because an edition resolves its data path against its own directory |

`check_catalog(root, manifest, reg, profile)` takes sdmxlib 0.80's `Check`
arguments: an `EditionRegistry` and the `check_edition` profile.

A deployment that keeps observations on object storage through a remote
`data_path` stays on statcatlib 0.11 until Phase 4 brings remote editions.

### Records need an identifier, and no text is invented in English

- `put()` raises `ValueError` for a publisher or creator without an id,
  where it used to hash the English (else French) name. SDMX ingest passes
  the agency id and CKAN ingest the organization slug; a CKAN organization
  with neither slug nor UUID now gives no publisher.
- A contact point is identified by its email, else its URL, else its phone,
  else every (tag, text) pair of its name, so contact ids change. A contact
  point with none of these raises `ValueError`.
- A dimension without a concept name is labelled by its id under `zxx`, and
  SDMX ingest labels an unnamed agency and an unresolved concept the same
  way, where it wrote the id as `en` (and `fr`).
- CKAN ingest stores each language under the tag the portal sends,
  including open.canada.ca's `en-t-fr` and `fr-t-en`, which it dropped.
  `fallback_en` is removed, so a package with no English title no longer
  gets its id as one. Untagged text is stored under `und`, and codes stored
  as text (subject slugs, frequency codes) under `zxx`.
- `ingest_ckan` records the language pairs a portal's schema declares
  (`CkanClient.alternate_languages()`); read them with
  `EditionView.language_alternates()`.

### Language tags are lowercase and checked

sdmxlib 0.79 stores every language tag in the form `sdmxlib.normalize_tag`
returns: lowercase, and well-formed by RFC 5646. statcatlib follows it:

- Every public `lang` parameter, every `.lang()` setter and the filters
  `has_spatial`, `has_keyword`, `title_contains` and `description_contains`
  normalise the tag they are given, so `lang="fr-CA"` finds a label stored
  under `fr-ca`. A malformed tag, such as `fr_CA!` or `fr_CA`, raises
  `sdmxlib.InvalidTagError`, a `ValueError`.
- CKAN ingest strips each tag and replaces `_` with `-` before it
  normalises it, so `fr_CA` is stored as `fr-ca`. A tag that is still
  malformed is dropped from its field with a WARNING, and `ingest_ckan`
  logs how many it dropped. When two tags normalise to one (`EN` and `en`),
  the first text is kept, with a WARNING.

`InternationalString` lookups return `sdmxlib.LocalisedString`. Read the
text as `name["en"].text`, or take a plain `dict` from `name.as_dict()`;
`name.get("en")` returns a `LocalisedString` or `None`.
