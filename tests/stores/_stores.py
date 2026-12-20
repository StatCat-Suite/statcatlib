"""Azurite in a container, for the `stores` tier (GH-98), and what the tier's tests record with.

Azurite runs from an image pinned by digest, the one sdmxlib's tier pins, on a
free local port, for the session. Phase 4 needs one emulator: the leaf rule
gives every store one code path, and an S3 catalog can hold no real edition in
Phase 4.

`RecordingOps` records every store call, a listing included, and refuses the
Inventory's paths. `ReadingOps` records a reader's calls, its listings
included, and fails any write. `KeyedRest` is
`AzureBlobRest` with Azurite's account key, the one path no deployment uses,
and signs each ``HEAD`` with SharedKey.

`upload` and `release_job` are the server path: an upload registers an edition in
``pending/``, and a run of the release job folds and releases it, with a
`FakeListing` for the access check and the test's clock. `record_uploaded` places
an uploaded edition in a blob Inventory with no release job: live at once when
the head's embargo is off, which the fold never records. The tests of readers,
of `CatalogAdmin` and of GC use it where they need a recorded edition and no
run. `seal_mix` seals the release job's 200-table corpus (Phase 5 Part 3).

Every store and DuckDB secret here names Azurite's loopback address and its
well-known key, so no test can reach a real account. `location` refuses any other
host, and nothing here builds a credential.
"""

from __future__ import annotations

import base64
import builtins
import hashlib
import hmac
import http.client
import multiprocessing
import shutil
import socket
import subprocess
import threading
import time
from collections.abc import Callable, Generator, Sequence
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import TYPE_CHECKING, Any, override
from unittest import mock
from urllib.parse import urlsplit

import attrs
import httpx2
import pytest
import sdmxlib as sl
from attrs import field, frozen
from obstore.store import AzureStore
from sdmxlib.edition import MANIFEST_NAME, Lifecycle, read_manifest
from sdmxlib.inventory import CATALOG_NAME, CURRENT_NAME, Root, record, routing_fields, sha256_hex

import statcatlib as sc
from statcatlib.jobs import AccessPolicy, ExpiryPolicy, JobsConfig, Principal, RetentionPolicy
from statcatlib.release import ReleaseJob
from statcatlib.store import blob as blob_module
from statcatlib.store.blob import (
    _AZURE_VERSION,
    AzureBlobRest,
    BlobInventoryStorage,
    BlobLocation,
    _ObjectOps,
    pull_edition,
)
from statcatlib.store.inventory import InventoryWriter
from statcatlib.store.working_copy import Edition, edition_kind, fold_lifecycle, recorded_routing
from statcatlib.testing import (
    STRUCTURE_PRODUCTS,
    CodrShape,
    CorpusGroup,
    codr_product,
    codr_structures,
    corpus_product_id,
)
from statcatlib.upload import _upload
from tests._fakes import FakeListing, grant

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

    from obstore import ObjectMeta
    from obstore.store import ObjectStore

#: Azurite's image, at the digest sdmxlib's `tests/stores/_stores.py` pins.
IMAGE = (
    "mcr.microsoft.com/azure-storage/azurite@sha256:830430c1da1a2d537e08f3e6764dd1f5ae00cf0346bcaf625b968ec3f0971fd5"
)

#: Azurite's well-known development account, the same in every install.
ACCOUNT = "devstoreaccount1"
KEY = "Eby8vdM02xNOcqFlqUwJPLlmEtlCDXJ1OUzFT50uSRZ6IFsuFq2UVErCz4I6tq/K1SZFPTOtr/KBHBeksoGMGw=="

#: The container every test writes under, each test at its own prefix.
CONTAINER = "catalogs"


def _docker(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run the docker CLI, found on PATH, with *args*: the tier's one subprocess."""
    docker = shutil.which("docker")
    if docker is None:
        msg = "no docker CLI on PATH"
        raise FileNotFoundError(msg)
    # The docker CLI from shutil.which; arguments are the module's pinned image and docker's own output.
    return subprocess.run([docker, *args], capture_output=True, text=True, check=check)  # noqa: S603


def runtime_missing() -> str | None:
    """Why no container can run here, or None when one can."""
    if shutil.which("docker") is None:
        return "no docker CLI on PATH; install Docker, or colima and the docker CLI"
    if _docker("info", check=False).returncode != 0:
        return "docker is installed and its daemon is not running; start it, for example with `colima start`"
    return None


@frozen
class Running:
    """Azurite, started for the session."""

    container: str
    host_port: int

    @property
    def base(self) -> str:
        return f"http://127.0.0.1:{self.host_port}"

    @property
    def endpoint(self) -> str:
        return f"{self.base}/{ACCOUNT}"


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def start() -> Running:
    """Run Azurite on a free local port, wait until it answers HTTP, and create `CONTAINER`."""
    port = _free_port()
    # The image's own command serves on every interface inside the container;
    # the port is published on 127.0.0.1 alone.
    container = _docker("run", "-d", "--rm", "-p", f"127.0.0.1:{port}:10000", IMAGE)
    running = Running(container.stdout.strip(), port)
    deadline = time.monotonic() + 120
    while True:
        try:
            httpx2.get(running.base, timeout=2)
        except httpx2.TransportError:
            if time.monotonic() > deadline:
                stop(running)
                raise
            time.sleep(0.5)
        else:
            break
    _create_container(running)
    return running


def stop(running: Running) -> None:
    """Remove the emulator's container and the anonymous volume its image declares."""
    _docker("rm", "-f", "-v", running.container, check=False)


def _shared_key(method: str, url: str, query: Mapping[str, str] | None = None) -> dict[str, str]:
    """The headers that sign a bodiless *method* request to *url* with Azure's SharedKey scheme, written out.

    The signature covers ``x-ms-date``, which Azure accepts within 15 minutes of
    its own clock. A signed URL carries a start time to the second instead, and
    Azurite answers 403 to one signed in the milliseconds its clock runs behind
    the host's (GH-136).

    Args:
        method: The HTTP method.
        url: The request's URL with no query string, its path quoted as sent.
        query: The request's query parameters.

    Returns:
        ``x-ms-date``, ``x-ms-version`` and ``Authorization``.
    """
    headers = {"x-ms-date": format_datetime(datetime.now(UTC), usegmt=True), "x-ms-version": _AZURE_VERSION}
    canonical = "".join(f"{k}:{v}\n" for k, v in sorted(headers.items()))
    # The resource is the account, then the URL's path. Azurite's URL path
    # starts with the account as well, so the emulator's resource names it twice.
    resource = f"/{ACCOUNT}{urlsplit(url).path}" + "".join(f"\n{k}:{v}" for k, v in sorted((query or {}).items()))
    to_sign = f"{method}\n" + "\n" * 11 + canonical + resource
    signature = base64.b64encode(hmac.new(base64.b64decode(KEY), to_sign.encode(), hashlib.sha256).digest()).decode()
    return {**headers, "Authorization": f"SharedKey {ACCOUNT}:{signature}"}


def _create_container(running: Running) -> None:
    """Create `CONTAINER` under a SharedKey signature, since `obstore` cannot create one."""
    url = f"{running.endpoint}/{CONTAINER}"
    query = {"restype": "container"}
    response = httpx2.put(url, params=query, headers=_shared_key("PUT", url, query))
    response.raise_for_status()


def location(running: Running, prefix: str, *, endpoint: str | None = None) -> BlobLocation:
    """A catalog at *prefix* in `CONTAINER`, with Azurite's key, reached through *endpoint* when given.

    Any endpoint off the loopback address raises, so no test store can reach a real account.
    """
    reached = endpoint or running.endpoint
    if urlsplit(reached).hostname != "127.0.0.1":
        msg = f"the stores tier reaches Azurite on 127.0.0.1 only, and was given {reached}"
        raise ValueError(msg)
    store = AzureStore(
        CONTAINER,
        prefix=prefix,
        account_name=ACCOUNT,
        account_key=KEY,
        endpoint=reached,
        client_options={"allow_http": True},
    )
    return BlobLocation(f"az://{CONTAINER}/{prefix}/", store)


def secret(running: Running) -> sl.StoreSecret:
    """The DuckDB secret reading Azurite, the only store DuckDB is given in this tier."""
    connection = (
        f"DefaultEndpointsProtocol=http;AccountName={ACCOUNT};AccountKey={KEY};BlobEndpoint={running.endpoint};"
    )
    return sl.StoreSecret("azure", options={"connection_string": connection})


@frozen
class Recorded:
    """One request a `RecordingProxy` forwarded."""

    method: str
    path: str
    headers: dict[str, str]
    size: int


@frozen
class RecordingProxy:
    """What `recording_proxy` yields: the endpoint to use, and the requests sent to it."""

    endpoint: str
    requests: list[Recorded] = field(factory=list)

    def puts(self, name: str) -> list[Recorded]:
        """The PUTs to any path holding *name*, block uploads included."""
        return [r for r in self.requests if r.method == "PUT" and name in r.path]


@contextmanager
def recording_proxy(running: Running) -> Generator[RecordingProxy]:
    """An HTTP proxy in front of Azurite, showing the headers and request counts `_ObjectOps` cannot."""
    recorded: list[Recorded] = []

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def __getattr__(self, name: str) -> Callable[[], None]:
            # BaseHTTPRequestHandler dispatches each method to `do_<METHOD>`.
            if name.startswith("do_"):
                return self._forward
            raise AttributeError(name)

        def _forward(self) -> None:
            length = int(self.headers.get("content-length") or 0)
            body = self.rfile.read(length) if length else None
            headers = {k.lower(): v for k, v in self.headers.items()}
            recorded.append(Recorded(self.command, self.path, headers, length))
            upstream = http.client.HTTPConnection("127.0.0.1", running.host_port, timeout=120)
            try:
                upstream.request(self.command, self.path, body=body, headers=headers)
                answer = upstream.getresponse()
                data = answer.read()
                self.send_response_only(answer.status, answer.reason)
                for key, value in answer.getheaders():
                    if key.lower() not in {"transfer-encoding", "connection", "content-length"}:
                        self.send_header(key, value)
                length_sent = answer.getheader("content-length") if self.command == "HEAD" else str(len(data))
                self.send_header("Content-Length", length_sent or "0")
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(data)
            finally:
                upstream.close()

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield RecordingProxy(f"http://127.0.0.1:{server.server_address[1]}/{ACCOUNT}", recorded)
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def race_once(monkeypatch: pytest.MonkeyPatch, writer: InventoryWriter, competing: Callable[[], object]) -> None:
    """Run *competing* inside *writer*'s first `try_commit`, before it writes, so it wins the race."""
    original = writer.try_commit
    calls: list[int] = []

    def raced(*args: Any, **kwargs: Any) -> Root:
        if not calls:
            calls.append(1)
            competing()
        return original(*args, **kwargs)

    monkeypatch.setattr(writer, "try_commit", raced)


class RecordingOps(_ObjectOps):
    """Records every store call, and refuses any call naming ``catalog.json``, ``inventory/`` or ``CURRENT``.

    A publish job has no access to those paths (spec §10.1), so a read there
    fails the test as a write does.
    """

    def __init__(self, store: ObjectStore) -> None:
        super().__init__(store)
        self.calls: list[tuple[str, str]] = []
        self.writes: list[str] = []
        self.before_put: Callable[[str], None] = lambda _path: None

    def _note(self, call: str, path: str) -> None:
        if path in {CATALOG_NAME, CURRENT_NAME} or path.startswith("inventory/"):
            pytest.fail(f"an upload called {call} on {path}")
        self.calls.append((call, path))

    def called(self, call: str) -> builtins.list[str]:
        """The paths of each call named *call*."""
        return [path for name, path in self.calls if name == call]

    @override
    def read(self, path: str) -> tuple[bytes, str | None] | None:
        self._note("read", path)
        return super().read(path)

    @override
    def head(self, path: str) -> ObjectMeta | None:
        self._note("head", path)
        return super().head(path)

    @override
    def put(self, path: str, data: bytes, **kwargs) -> str | None:
        self._note("put", path)
        self.before_put(path)
        written = super().put(path, data, **kwargs)
        self.writes.append(path)
        return written

    @override
    def list(self, prefix: str) -> Iterator[ObjectMeta]:
        self._note("list", prefix)
        return super().list(prefix)


def recording_location(running: Running, prefix: str, *, endpoint: str | None = None) -> BlobLocation:
    """`location`, with a `RecordingOps` as its route to the store."""
    plain = location(running, prefix, endpoint=endpoint)
    return BlobLocation(plain.uri, plain.store, ops=RecordingOps(plain.store))


class ReadingOps(_ObjectOps):
    """Records every read of a store, and fails the test on any write: a reader writes nothing to its catalog."""

    def __init__(self, store: ObjectStore) -> None:
        super().__init__(store)
        self.reads: list[str] = []

    def under(self, prefix: str) -> builtins.list[str]:
        """The paths read that start with *prefix*."""
        return [path for path in self.reads if path.startswith(prefix)]

    @override
    def read(self, path: str) -> tuple[bytes, str | None] | None:
        self.reads.append(path)
        return super().read(path)

    @override
    def head(self, path: str) -> ObjectMeta | None:
        self.reads.append(path)
        return super().head(path)

    @override
    def list(self, prefix: str) -> Iterator[ObjectMeta]:
        self.reads.append(prefix)
        return super().list(prefix)

    @override
    def put(self, path: str, data: bytes, **kwargs) -> str | None:
        pytest.fail(f"a reader wrote {path}")

    @override
    def delete(self, path: str) -> None:
        pytest.fail(f"a reader deleted {path}")


def reader(written: BlobLocation, running: Running, cache_dir: Path) -> BlobLocation:
    """The location a reader opens: the catalog of *written*, with Azurite's secret, *cache_dir* and a `ReadingOps`."""
    store = written.store
    return attrs.evolve(written, secrets=(secret(running),), cache_dir=cache_dir, ops=ReadingOps(store))


def pull_at_the_rename(
    running: Running,
    prefix: str,
    ids: Sequence[str],
    raw: bytes,
    dest: Path,
    barrier: Any,
) -> None:
    """Pull an edition in a process of its own, waiting at *barrier* until every other pull is ready to rename."""
    original = blob_module._publish

    def publish(*args: Any) -> None:
        barrier.wait(120)
        original(*args)

    product_id, edition_id = ids
    with mock.patch.object(blob_module, "_publish", publish):
        pull_edition(location(running, prefix), product_id, edition_id, raw, dest)


class KeyedRest(AzureBlobRest):
    """`AzureBlobRest` over Azurite's account key: the ``HEAD`` that `AzureBlobRest` sends, under a SharedKey signature.

    `obstore` does not read ``Content-MD5`` (F8), so the test path sends
    ``Get Blob Properties`` as the deployed path does, to the same URL, and
    `AzureBlobRest.head` reads the answer.
    """

    @override
    def _send(self, path: str) -> httpx2.Response:
        url = self._url(path)
        return self._client.head(url, headers=_shared_key("HEAD", url))


def upload(location: BlobLocation, edition_dir: Path, *, release_at: datetime | None = None) -> Edition:
    """Upload an edition and register it in ``pending/``, as ``statcat upload`` does; the edition, unrecorded."""
    with KeyedRest(location) as rest:
        _upload(edition_dir, location, release_at=release_at, rest=rest)
    manifest = read_manifest(edition_dir)
    sha = sha256_hex((edition_dir / MANIFEST_NAME).read_bytes())
    return Edition(manifest.edition_id, manifest.product_id, manifest.previous, sha)


#: The object id every `release_job`'s listing grants a blob-read role, and its configuration allows.
RELEASE_IDENTITY = "oid-release"

#: Azurite's account as a resource id, for ``[access] storage_account``.
ACCOUNT_ID = f"/subscriptions/sub/resourceGroups/rg/providers/Microsoft.Storage/storageAccounts/{ACCOUNT}"


def jobs_config(*, retire_after: timedelta = timedelta(days=90)) -> JobsConfig:
    """The design's retention values, and an ``[access]`` that names Azurite's account and `CONTAINER`."""
    retention = RetentionPolicy(
        backup=timedelta(days=30),
        gc_window=timedelta(days=35),
        tombstone_window=timedelta(days=400),
        inventory_window=timedelta(days=36),
        retire_after=retire_after,
        pod_staleness=timedelta(minutes=5),
    )
    access = AccessPolicy(
        storage_account=ACCOUNT_ID,
        container=CONTAINER,
        allowlist=(Principal(RELEASE_IDENTITY, "release job"),),
        sentinels=(),
    )
    return JobsConfig(retention=retention, access=access, expiry=ExpiryPolicy(), sha256="0" * 64)


@contextmanager
def release_job(location: BlobLocation, *, clock: Callable[[], datetime] | None = None) -> Generator[ReleaseJob]:
    """A release job over *location*: Azurite's digest read, a `FakeListing` that passes, and *clock* or this machine's.

    Azurite has no role assignment, so the listing is a fake; `tests/test_access_listing.py`
    runs `AzureReaderListing` against `HttpMock`.
    """
    storage = BlobInventoryStorage(location, actor="release", clock=clock or (lambda: datetime.now(UTC)))
    with KeyedRest(location) as rest:
        yield ReleaseJob(
            location,
            jobs_config(),
            rest=rest,
            listing=FakeListing([grant(RELEASE_IDENTITY)], sentinels=()),
            storage=storage,
        )


#: The 200-table release of Phase 5's gating test, in the plan's mix: 10 one-table products, and grouped products of
#: 5, 10 and 15 tables and eight of 20.
RELEASE_MIX = (
    CorpusGroup(10),
    CorpusGroup(1, tables=5),
    CorpusGroup(1, tables=10),
    CorpusGroup(1, tables=15),
    CorpusGroup(8, tables=20),
)

#: A grouped product beside the mix, of 12 tables, for the refusal that holds back all of one product's tables.
HELD_BACK = CorpusGroup(1, tables=12)

#: The smallest corpus shape: each edition's size is its two DuckDB files.
_MIX_SHAPE = CodrShape(geography_codes=6, geography_depth=2, classification_codes=(3, 3, 3), observations=4)


#: The processes `seal_mix` seals the data products in.
_MIX_WORKERS = 4


def _seal_mix_product(root: str, product_id: str, tables: int) -> str:
    """Seal one data product of the mix into the catalog at *root*, in a `seal_mix` worker process."""
    with sc.Catalog.create(Path(root), exist_ok=True) as cat:
        return codr_product(cat, product_id, tables=tables, shape=_MIX_SHAPE).edition_id


def seal_mix(root: Path) -> dict[str, Path]:
    """Seal `RELEASE_MIX`, `HELD_BACK` and their three structure products in a local catalog at *root*.

    The structure products seal first. The 22 data products then seal in
    `_MIX_WORKERS` processes at once, each its own product, as concurrent
    publishers do: a lost Inventory race re-applies the record. Sealed one
    after another they took about 45 s.

    Returns:
        Each product's sealed edition directory, by product: 22 data products
        and the structure products they are cut from.
    """
    with sc.Catalog.create(root) as cat:
        codr_structures(cat, shape=_MIX_SHAPE)
    groups = [(group, index) for group in (*RELEASE_MIX, HELD_BACK) for index in range(group.products)]
    products = [corpus_product_id(group, index) for group, index in groups]
    tables = [group.tables for group, _ in groups]
    spawn = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(max_workers=_MIX_WORKERS, mp_context=spawn) as pool:
        list(pool.map(_seal_mix_product, [str(root)] * len(products), products, tables))
    with sc.Catalog.open(root) as cat:
        editions = {name: cat.product(name).editions()[0] for name in (*STRUCTURE_PRODUCTS, *products)}
    return {name: root / "products" / name / edition.edition_id for name, edition in editions.items()}


def record_uploaded(
    writer: InventoryWriter,
    location: BlobLocation,
    edition_dir: Path,
    *,
    lifecycle: Lifecycle | None = None,
    release_at: datetime | None = None,
) -> Edition:
    """Upload an edition and record it in the blob Inventory with no release job and no cross-product rule (D8).

    The record is ``live`` when the head's embargo is off, where the release
    job's fold always records ``embargoed``. With no *lifecycle*, the record
    takes the one `fold_lifecycle` resolves, as the fold does (Phase 5 D3).
    """
    with KeyedRest(location) as rest:
        _upload(edition_dir, location, release_at=release_at, rest=rest)
    manifest = read_manifest(edition_dir)
    product = manifest.product_id
    kind = edition_kind(manifest)
    full = writer.full()
    head = None if full is None else full.root
    sha = sha256_hex((edition_dir / MANIFEST_NAME).read_bytes())
    dataflows, pull_bytes, artefacts, canonical_form = recorded_routing(routing_fields(manifest))
    held = full.leaf(product) if full is not None and product in full.products() else None
    leaf = record(
        held,
        product_id=product,
        now=writer.storage.now(),
        kind=kind,
        previous=manifest.previous,
        schema_version=manifest.schema_version,
        edition_id=manifest.edition_id,
        lifecycle=fold_lifecycle(held, manifest) if lifecycle is None else lifecycle,
        embargo=full.embargo if full is not None else False,
        release_at=release_at,
        retired={t.edition_id for t in full.retired if t.product_id == product} if full is not None else (),
        manifest_sha256=sha,
        dataflows=dataflows,
        pull_bytes=pull_bytes,
        artefacts=artefacts,
        canonical_form=canonical_form,
    )
    writer.try_commit(head, {product: leaf}, kind="seal", reason="record_uploaded")
    return Edition(manifest.edition_id, product, manifest.previous, sha)
