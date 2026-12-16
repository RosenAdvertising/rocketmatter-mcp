"""In-memory double of the LCS /v1 API for offline tests.

All records are synthetic. The double stands in for ``requests.Session`` inside a
real ``LCSClient``, so every test exercises the client's own paging, merge and
error handling. Every request that is not a GET is appended to ``mutations``.

Field names on invoices, payments and time entries are test data. They are not a
statement about what a real Rocket Matter account returns.
"""

from __future__ import annotations

import json
import time
from unittest.mock import Mock
from urllib.parse import urlsplit

import requests

from rocketmatter_mcp.client import LCSClient

AGEING_DATE = "2026-12-01"
MATTER = "matter-1001"
OTHER_MATTER = "matter-1002"
CLIENT = "client-2001"

# Due dates that fall 10, 45, 75 and 150 days before AGEING_DATE.
_DUE = {
    "0-30": "2026-11-21",
    "31-60": "2026-10-17",
    "61-90": "2026-09-17",
    "over-90": "2026-07-04",
}


def _invoices() -> list[dict]:
    """201 invoices of 1,000.00 each, so a 200-record page is not the whole set."""
    rows = []
    for index in range(1, 202):
        if index <= 50:
            bucket = "0-30"
        elif index <= 100:
            bucket = "31-60"
        elif index <= 150:
            bucket = "61-90"
        else:
            bucket = "over-90"
        rows.append(
            {
                "id": f"inv-{index:04d}",
                "invoiceNumber": f"{index:04d}",
                "matterId": MATTER if index % 2 else OTHER_MATTER,
                "invoiceDate": _DUE[bucket],
                # One invoice has no due date and ages from its invoice date.
                "dueDate": None if index == 200 else _DUE[bucket],
                "total": 1000.0,
            }
        )
    return rows


def _payments() -> list[dict]:
    """223 payments: 200 small ones fill page one; the rest land on page two."""
    rows = []

    def pay(invoice: int, amount: float) -> None:
        rows.append(
            {
                "id": f"pay-{len(rows) + 1:04d}",
                "invoiceId": f"inv-{invoice:04d}",
                "amount": amount,
                "paymentDate": "2026-11-25",
            }
        )

    for invoice in range(101, 151):  # four instalments of 25.00, 900.00 left
        for _ in range(4):
            pay(invoice, 25.0)
    for invoice in range(1, 11):  # paid in full
        pay(invoice, 1000.0)
    for invoice in range(51, 61):  # 400.00 paid, 600.00 left
        pay(invoice, 400.0)
    pay(151, 300.0)  # two part payments, 500.00 left
    pay(151, 200.0)
    pay(201, 250.0)  # the invoice on page two, 750.00 left
    return rows


def _time_entries() -> list[dict]:
    """201 half-hour entries on MATTER, the first 81 billed, plus 5 elsewhere."""
    rows = [
        {
            "id": f"time-{index:04d}",
            "matterId": MATTER,
            "hours": 0.5,
            "rate": 200.0,
            "billed": index <= 81,
        }
        for index in range(1, 202)
    ]
    rows += [
        {
            "id": f"time-{index:04d}",
            "matterId": OTHER_MATTER,
            "hours": 1.0,
            "rate": 200.0,
            "billed": False,
        }
        for index in range(202, 207)
    ]
    return rows


def records() -> dict[str, list[dict]]:
    return {
        "clients": [
            {"id": CLIENT, "name": "Example Client LLC", "displayName": "Example"},
            {"id": "client-2002", "name": "Sample Holdings", "displayName": "Sample"},
        ],
        "matters": [
            {"id": MATTER, "clientId": CLIENT, "matterName": "Example v. Sample"},
            {"id": OTHER_MATTER, "clientId": "client-2002", "matterName": "Lease"},
        ],
        "contacts": [{"id": "contact-3001", "name": "Example Contact"}],
        "time-entries": _time_entries(),
        "expense": [
            {"id": "exp-0001", "matterId": MATTER, "amount": 75.0, "billed": False},
            {
                "id": "exp-0002",
                "matterId": OTHER_MATTER,
                "amount": 40.0,
                "billed": False,
            },
            {"id": "exp-0003", "matterId": MATTER, "amount": 25.0, "billed": True},
        ],
        "invoices": _invoices(),
        "payments": _payments(),
        "transactions": [
            {"id": "txn-0001", "matterId": MATTER, "bankId": "bank-1", "amount": 500.0}
        ],
        "documents": [
            {"id": "doc-0001", "name": "engagement-letter.pdf"},
            {"id": "doc-0002", "name": "retainer.pdf"},
        ],
        "users": [
            {"id": index, "name": f"Example User {index}", "defaultRate": 200.0}
            for index in range(1, 102)
        ],
        "text-shortcuts": [{"id": 1, "shortcut": "ex", "text": "Example text"}],
    }


# Query parameters each list endpoint honours. Anything else is ignored, which
# is how the vendor behaves.
_FILTERS = {
    "matters": {"clientId": "clientId", "matterName": "matterName"},
    "clients": {"name": "name", "displayName": "displayName"},
    "time-entries": {"matterId": "matterId"},
    "transactions": {"matterId": "matterId", "bankId": "bankId"},
}


def _response(status: int, payload=None, headers=None) -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response._content = b"" if payload is None else json.dumps(payload).encode()
    response.headers["Content-Type"] = "application/json"
    response.headers.update(headers or {})
    return response


class FakeVendor:
    """Stands in for ``requests.Session`` and records what the client sends."""

    def __init__(self) -> None:
        self.data = records()
        self.requests: list[tuple[str, str, dict]] = []
        self.mutations: list[tuple[str, str]] = []
        # Set to a (status, payload, headers) tuple or an exception to simulate
        # a vendor failure on every request until cleared.
        self.failure: tuple[int, dict, dict[str, str]] | BaseException | None = None
        self.access_token = "synthetic-access-token"

    # -- requests.Session surface -------------------------------------------

    def request(self, method, url, params=None, json=None, headers=None, **_kwargs):
        path = urlsplit(url).path.split("/v1/", 1)[1]
        self.requests.append((method, path, dict(params or {})))
        if method != "GET":
            self.mutations.append((method, path))
        if isinstance(self.failure, BaseException):
            raise self.failure
        if self.failure is not None:
            return _response(*self.failure)
        resource, _, record_id = path.partition("/")
        if method == "GET" and resource == "codes":
            return _response(200, {"items": [{"code": "L110", "type": "task"}]})
        if resource not in self.data:
            return _response(404, {"message": "no such route"})
        rows = self.data[resource]
        if method == "GET" and not record_id:
            return self._page(resource, rows, params or {})
        if method == "POST":
            record = {"id": f"{resource}-new-{len(rows) + 1}", **(json or {})}
            rows.append(record)
            return _response(201, record)
        match = next((row for row in rows if str(row["id"]) == record_id), None)
        if match is None:
            return _response(404, {"message": "record not found"})
        if method == "GET":
            return _response(200, match)
        if method in {"PUT", "PATCH"}:
            match.clear()
            match.update(json or {})
            return _response(200, match)
        if method == "DELETE":
            rows.remove(match)
            return _response(204)
        return _response(405, {"message": "method not allowed"})

    def _page(self, resource, rows, params):
        for query, field in _FILTERS.get(resource, {}).items():
            if params.get(query) is not None:
                rows = [row for row in rows if row.get(field) == params[query]]
        page, size = int(params["page"]), int(params["pageSize"])
        items = rows[(page - 1) * size : page * size]
        if resource == "documents":
            return _response(200, items)
        return _response(
            200,
            {
                "page": page,
                "pageSize": size,
                "totalCount": len(rows),
                "items": items,
                "totalPages": max(1, -(-len(rows) // size)),
            },
        )

    # -- client factory ------------------------------------------------------

    def client(self) -> LCSClient:
        """A real ``LCSClient`` wired to this double, with no file or network use."""
        vendor = self

        class OfflineClient(LCSClient):
            def refresh(self) -> None:
                """Token refresh is a vendor call; offline it changes nothing."""

        instance = object.__new__(OfflineClient)
        instance.session = Mock(spec_set=requests.Session, request=vendor.request)
        instance._api_key = "synthetic-api-key"
        instance._client_id = "synthetic-client-id"
        instance._client_secret = "synthetic-client-secret"
        instance._tokens = {
            "access_token": vendor.access_token,
            "refresh_token": "synthetic-refresh-token",
            "expires_at": time.time() + 3600,
        }
        return instance
