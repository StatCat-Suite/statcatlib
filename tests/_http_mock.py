"""`HttpMock`: answers `httpx2` requests in tests, as `pytest-httpx` answered `httpx` ones (GH-188).

`pytest-httpx` 0.36 and respx 0.23 patch `httpx`'s transports, and `httpx2` is
a separate package with its own classes, so neither sees statcatlib's
requests. `HttpMock` patches `httpx2.HTTPTransport.handle_request` and keeps
the `pytest-httpx` rules the tests were written against:

- A response is registered with `add_response`, `add_exception` or
  `add_callback`, each with optional ``url`` and ``method`` matchers. A ``url``
  string matches the request's URL with the query compared as a set of
  parameters, so their order does not matter. No ``url`` matches every URL.
- Of the registrations that match a request, the first one not yet used
  answers it. When every match has been used, the last one answers again if it
  was registered with ``is_reusable=True``.
- A request that nothing answers raises `httpx2.TimeoutException` and fails
  the test at teardown, and so does a registration no request used.

The ``http_mock`` fixture in ``tests/conftest.py`` installs one for a test.
"""

from __future__ import annotations

import json as jsonlib
from typing import TYPE_CHECKING

import attrs
import httpx2

if TYPE_CHECKING:
    from collections.abc import Callable

    import pytest

#: What a callback returns: a response, or `None` to leave the request unanswered.
type Callback = Callable[[httpx2.Request], httpx2.Response | None]


def _params(url: httpx2.URL) -> dict[str, list[str]]:
    """The URL's query as a mapping of each name to its values, for an order-free compare."""
    return {name: url.params.get_list(name) for name in url.params}


@attrs.define
class _Registration:
    """One registered answer, its matchers, and how often it answered."""

    callback: Callback
    url: httpx2.URL | None
    method: str | None
    is_reusable: bool
    calls: int = 0

    def matches(self, request: httpx2.Request) -> bool:
        """Whether *request* has this registration's method and URL."""
        if self.method is not None and request.method != self.method:
            return False
        if self.url is None:
            return True
        return _params(self.url) == _params(request.url) and self.url.copy_with(query=None) == request.url.copy_with(
            query=None
        )

    def describe(self) -> str:
        """The matchers, for a failure message."""
        return f"{self.method or 'any method'} on {self.url or 'any URL'}"


@attrs.define
class HttpMock:
    """The registered answers and the requests sent, for one test."""

    _registrations: list[_Registration] = attrs.field(factory=list, init=False)
    _requests: list[httpx2.Request] = attrs.field(factory=list, init=False)
    _unmatched: list[httpx2.Request] = attrs.field(factory=list, init=False)

    def add_callback(
        self, callback: Callback, *, url: str | None = None, method: str | None = None, is_reusable: bool = False
    ) -> None:
        """Answer a matching request with what *callback* returns for it."""
        self._registrations.append(
            _Registration(
                callback,
                httpx2.URL(url) if url is not None else None,
                method.upper() if method is not None else None,
                is_reusable,
            )
        )

    def add_response(
        self,
        *,
        url: str | None = None,
        method: str | None = None,
        status_code: int = 200,
        headers: dict[str, str] | None = None,
        json: object = None,
        text: str | None = None,
        is_reusable: bool = False,
    ) -> None:
        """Answer a matching request with a response of *status_code*, *headers* and a *json* or *text* body."""
        content = jsonlib.dumps(json).encode() if json is not None else (text or "").encode()
        merged = {"Content-Type": "application/json"} if json is not None else {}
        merged.update(headers or {})

        def answer(request: httpx2.Request) -> httpx2.Response:
            return httpx2.Response(status_code, headers=merged, content=content, request=request)

        self.add_callback(answer, url=url, method=method, is_reusable=is_reusable)

    def add_exception(self, exception: Exception, *, url: str | None = None, method: str | None = None) -> None:
        """Raise *exception* for a matching request, with the request attached when it is an `httpx2.RequestError`."""

        def fail(request: httpx2.Request) -> httpx2.Response:
            if isinstance(exception, httpx2.RequestError):
                exception.request = request
            raise exception

        self.add_callback(fail, url=url, method=method)

    def get_requests(self) -> list[httpx2.Request]:
        """Every request sent, in order."""
        return list(self._requests)

    def get_request(self) -> httpx2.Request | None:
        """The one request sent, or `None` when none was.

        Raises:
            AssertionError: More than one request was sent.
        """
        assert len(self._requests) <= 1, f"{len(self._requests)} requests were sent; use get_requests"
        return self._requests[0] if self._requests else None

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        """Answer *request* from the registrations, as the patched transport.

        Raises:
            httpx2.TimeoutException: No registration answers the request.
        """
        request.read()
        self._requests.append(request)
        callback = self._pick(request)
        response = callback(request) if callback is not None else None
        if response is None:
            self._unmatched.append(request)
            message = f"No response registered for {request.method} {request.url}"
            raise httpx2.TimeoutException(message, request=request)
        return response

    def _pick(self, request: httpx2.Request) -> Callback | None:
        """The first unused registration matching *request*, else the last match if it is reusable."""
        matching = [registration for registration in self._registrations if registration.matches(request)]
        for registration in matching:
            if registration.calls == 0:
                registration.calls += 1
                return registration.callback
        if matching and matching[-1].is_reusable:
            matching[-1].calls += 1
            return matching[-1].callback
        return None

    def check(self) -> None:
        """Fail when a registration went unused or a request went unanswered.

        Raises:
            AssertionError: A registration answered no request, or a request matched no registration.
        """
        unused = [registration.describe() for registration in self._registrations if registration.calls == 0]
        assert not unused, f"Responses registered and never requested: {unused}"
        unmatched = [f"{request.method} {request.url}" for request in self._unmatched]
        assert not unmatched, f"Requests no response was registered for: {unmatched}"


def install(monkeypatch: pytest.MonkeyPatch) -> HttpMock:
    """Route every `httpx2.HTTPTransport` request in the test to a new `HttpMock`, and return it."""
    mock = HttpMock()

    def handle_request(_transport: httpx2.HTTPTransport, request: httpx2.Request) -> httpx2.Response:
        return mock.handle(request)

    monkeypatch.setattr(httpx2.HTTPTransport, "handle_request", handle_request)
    return mock
