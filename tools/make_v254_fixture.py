"""Build ``tests/fixtures/v254_catalog.tar.xz``: a CODR catalog sealed at store schema 2.54, canonical form 1.

Run it with statcatlib 0.23.1, the last release on sdmxlib 0.96 (store schema
2.54, canonical form ``"1"``), from a directory outside the repository, so the
environment cannot import this checkout's ``src/``:

    cd "$(mktemp -d)"
    env -u VIRTUAL_ENV uv run --no-project --isolated --with "statcatlib==0.23.1" \
        python -I /path/to/statcatlib/tools/make_v254_fixture.py

Every manifest and Inventory entry then records ``"schema_version": "2.54"``,
and every manifest ``"canonical_form": "1"``.

The catalog is `statcatlib.testing`'s CODR generator at seed 3 and the shape
below:

- ``structure-geo``, ``structure-classifications`` and
  ``structure-concepts``, the three structure products, each with one live
  edition.
- ``table-a``, a data product with one live edition, its codelists cut to
  partials, each recording a ``partial_of`` at form 1.
- ``table-b``, a data product with no edition and an unsealed working copy
  filled under 0.23.1, whose ``statcat._meta.partial_of`` holds form 1
  fingerprints.

The tests that read it (``tests/test_reseal_254.py``) unpack it into a
temporary directory.
"""

from __future__ import annotations

import shutil
import tarfile
import tempfile
from pathlib import Path

import statcatlib as sc
from statcatlib.testing import CodrShape, codr_product, codr_structures, codr_working_copy

ARCHIVE = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "v254_catalog.tar.xz"
SEED = 3
SHAPE = CodrShape(geography_codes=200, geography_depth=3, classification_codes=(40, 20), observations=200)


def main() -> None:
    """Write the fixture archive, replacing any earlier one."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "v254_catalog"
        with sc.Catalog.create(root) as cat:
            codr_structures(cat, seed=SEED, shape=SHAPE)
            codr_product(cat, "table-a", seed=SEED, shape=SHAPE)
            codr_working_copy(cat, "table-b", seed=SEED, shape=SHAPE).close()
        ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
        with tarfile.open(ARCHIVE, "w:xz", preset=9) as tar:
            tar.add(root, arcname="v254_catalog")
        shutil.rmtree(root)


if __name__ == "__main__":
    main()
