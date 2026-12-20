# tools

## Overview

`tools/` holds four stdlib-only Python scripts that `just ci` runs as gates,
and two scripts that build test fixtures. Each gate prints its findings and
exits 0 by default, and exits 1 on any finding under `--check`. The justfile
runs each one as `uv run python tools/<script> --check`, and the `check`
recipe runs all four with `lint`, `checkfmt` and `typecheck`.
`make_v252_fixture.py` and `make_v254_fixture.py` run by hand and are no
gates.

## Interface

- `check_docstrings.py` (GH-9, recipe `check-docstrings`): scans
  `src/statcatlib/**/*.py` for Sphinx roles, RST literal blocks (`Example::`,
  `Note::`, …), NumPy section rules, and `Parameters:` / `Arguments:` /
  `Params:` headers, then runs `uv run pydoclint` with the `pyproject.toml`
  config and reports its findings. Functions the tests import: `rst_markup`,
  `numpy_sections`, `argument_section_names`, `pydoclint_findings`, `ARMS`.
- `check_indexes.py` (recipe `check-indexes`): scans git-tracked files for
  package-index directives (`--index-url`, `UV_INDEX*`, `PIP_INDEX_URL`,
  `[[tool.uv.index]]` `url=`, …) that name a host outside the public PyPI
  allow-list or use an uncheckable variable. It skips files over
  `_MAX_BYTES` (4,000,000), files with a NUL byte in the first 8192 bytes,
  and files that raise `OSError` on read. Also flags tracked `.netrc`,
  `.pypirc`, `pip.conf`, `pip.ini` or `uv.lock`, and a `uv.lock` that is not
  gitignored. Functions the tests import: `is_public`, `hosts_in`,
  `directive_value`, `scan_text`, `tracked_files`, `structural_findings`,
  `survey`, `Finding`, `CREDENTIAL_BEARING_FILES`, `SELF_EXEMPT`.
- `check_prose.py` (GH-28, recipe `check-prose`): flags Markdown headings ending
  in `?` and the 10 banned phrase regexes in `PHRASES`. Reads `docs/`,
  `README.md`, `CLAUDE.md`, `llms.txt`, and the `.py` / `.toml` files under
  `src/`, `tests/`, `tools/` plus `justfile`, `pyproject.toml`, `ruff.toml` and
  `pyrefly.toml`. Markdown lines inside code fences are skipped by both
  checks. Public names: `find`, `MARKDOWN`, `CODE`, `PHRASES`.
- `count_any.py` (recipe `check-any`): counts whole-word `Any` in `src/**/*.py`,
  excluding comments, docstrings and import lines, and including uses of
  module-level aliases built from `Any`. Compares the total with
  `any_baseline.txt`. Flags: `--check`, `--write`; with both, `--write` wins
  and the run exits 0. Public functions: `alias_names`, `count_file`,
  `survey`.
- `any_baseline.txt`: the `Any` ratchet baseline (currently `7`) after a
  3-line comment header.
- `make_v252_fixture.py` (GH-180): writes `tests/fixtures/v252_catalog.tar.xz`,
  a catalog whose editions are at sdmxlib store schema 2.52, for
  `tests/test_reseal_252.py` and `tests/stores/test_release_job.py`. It runs
  under statcatlib 0.22.0, the last release on sdmxlib 0.95, from a
  directory outside the repository so it cannot import this checkout's
  `src/`: `env -u VIRTUAL_ENV uv run --no-project --isolated --with
  "statcatlib[search]==0.22.0" python -I /path/to/tools/make_v252_fixture.py`.
  The catalog holds product `sealed` (an SDMX dataflow with a coded
  dimension, a binding with two observations, its concepts, a
  reference-metadata set and a CKAN-shaped dataset, indexed with
  `StubEncoder` under the model name `stub-encoder`, codes and reference
  metadata included), product `open` (a live edition and an unsealed working
  copy), and structure products `structure-geo` (codelist `S:CL_REGION`) and
  `structure-dsd` (a data structure whose dimension takes it). It imports
  statcatlib and is not stdlib-only.
- `make_v254_fixture.py` (GH-185): writes `tests/fixtures/v254_catalog.tar.xz`,
  a CODR catalog at store schema 2.54 and canonical form 1, for
  `tests/test_reseal_254.py`. It runs the same way under statcatlib 0.23.1,
  the last release on sdmxlib 0.96: `env -u VIRTUAL_ENV uv run --no-project
  --isolated --with "statcatlib==0.23.1" python -I
  /path/to/tools/make_v254_fixture.py`. The catalog holds the three CODR
  structure products, data product `table-a` (partials recording a
  `partial_of` at form 1) and data product `table-b` (an unsealed working copy
  filled under 0.23.1), all from `statcatlib.testing` at seed 3. It imports
  statcatlib and is not stdlib-only.

## Invariants

- Every script resolves the repo root as `Path(__file__).resolve().parent.parent`,
  so results do not depend on the working directory.
- `check_docstrings.py` and `check_indexes.py` exit 2 when their external tool
  cannot run (`uv` missing or pydoclint exiting other than 0 or 1; `git`
  missing). A failing `git ls-files` (run with `check=True`) ends
  `check_indexes.py` with a traceback.
- `count_any.py --check` is a two-way ratchet: the total must equal the
  baseline. A fall also fails until `--write` records the new count, and a
  missing baseline fails with an error on stderr. The module docstring and
  the `--check` help still describe a one-way check ("fail if above
  baseline").
- `check_indexes.py` uses an allow-list (`PUBLIC_INDEX_HOSTS`: `pypi.org`,
  `www.pypi.org`, `files.pythonhosted.org`, `test.pypi.org`, `upload.pypi.org`)
  and never names a private host. A directive counts only when a value is
  assigned to it, and a single-label value with no dot (`--trusted-host
  mirror`) is not reported. It reports a non-public URL on a directive line
  even inside a comment.
- `check_prose.py` exempts itself and the `## Writing style` section of
  `CLAUDE.md`, which quotes the banned phrases. `CHANGELOG.md` and `design/`
  are left out as the historical record.
- `check_indexes.py` exempts itself and `tests/test_check_indexes.py`.
- `check_docstrings.py` parses pydoclint's stderr together with stdout, since
  pydoclint writes findings to stderr.

## Side Effects

- `count_any.py --write` overwrites `tools/any_baseline.txt`. No justfile recipe
  passes `--write`. `make_v252_fixture.py` and `make_v254_fixture.py` build the
  catalog in a temporary directory and replace their archive in
  `tests/fixtures/`. No other script
  writes a file.
- `check_docstrings.py` runs `uv run pydoclint` as a subprocess, which may sync
  the uv environment.
- `check_indexes.py` runs `git ls-files -z` and `git check-ignore -q uv.lock`,
  both read-only.
- Findings go to stdout; tool-failure messages and `count_any.py --check` errors
  go to stderr.

## Verification

- Run: `just check` (all four scripts), or `just ci` for the full gate.
