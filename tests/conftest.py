"""Shared test setup: an isolated environment and the offline contract adapter.

The isolation block runs before any test module imports the package, because
the client resolves credentials at import time. Without it the suite would
consult the operating system keyring and the user's own fallback file.
"""

from __future__ import annotations

import os
import sys
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

_TEST_HOME = tempfile.TemporaryDirectory(prefix="rocketmatter-mcp-tests-")
_HOME = _TEST_HOME.name
for _name in [name for name in os.environ if name.startswith("ROCKETMATTER_")]:
    del os.environ[_name]
os.environ.update(
    {
        "HOME": _HOME,
        "PYTEST_DEBUG_TEMPROOT": _HOME,
        "USERPROFILE": _HOME,
        "ROCKETMATTER_MCP_USE_KEYRING": "0",
        "PYTHON_KEYRING_BACKEND": "keyring.backends.null.Keyring",
    }
)

import pytest  # noqa: E402
import requests  # noqa: E402
from mcp import ClientSession, types  # noqa: E402
from mcp.client._memory import InMemoryTransport  # noqa: E402

from rocketmatter_mcp import server  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fake_vendor import AGEING_DATE, CLIENT, MATTER, FakeVendor  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]

# One simulated vendor failure per public error code. Each probe is a read.
_PROBES = {
    "AUTH_FAILED": (401, "list_invoices", {}),
    "PERMISSION_DENIED": (403, "list_text_shortcuts", {}),
    "NOT_FOUND": (404, "get_invoice", {"invoice_id": "inv-9999"}),
    "VALIDATION_ERROR": (400, "get_codes", {"matter_id": MATTER}),
    "RATE_LIMITED": (429, "list_payments", {}),
    "UPSTREAM_ERROR": (503, "list_matters", {}),
    "TIMEOUT": (None, "list_clients", {}),
    "UNSUPPORTED": (501, "list_documents", {}),
}


class OfflineServer:
    """The real server and an in-memory client session over a ``FakeVendor``."""

    name = "rocketmatter"
    metadata = server.TOOL_METADATA
    stdio = "rocketmatter_mcp.server:main"
    prompt_samples = {
        "matter_billing_review": {"matter_id": MATTER},
        "new_matter_intake": {"client_id": CLIENT, "client_name": "Example Client LLC"},
        "accounts_receivable_review": {"as_of_date": AGEING_DATE},
    }
    tool_samples = {
        "list_matters": {"client_id": CLIENT},
        "get_matter": {"matter_id": MATTER},
        "list_clients": {"name": "Example Client LLC"},
        "get_client": {"client_id": CLIENT},
        "list_contacts": {},
        "get_contact": {"contact_id": "contact-3001"},
        "list_time_entries": {"matter_id": MATTER, "page": 1, "page_size": 200},
        "get_time_entry": {"time_entry_id": "time-0001"},
        "list_expenses": {},
        "get_expense": {"expense_id": "exp-0001"},
        "list_invoices": {"page": 1, "page_size": 2},
        "get_invoice": {"invoice_id": "inv-0001"},
        "list_payments": {"page": 2, "page_size": 200},
        "list_transactions": {"matter_id": MATTER},
        "get_transaction": {"transaction_id": "txn-0001"},
        "list_documents": {},
        "list_users": {},
        "get_user": {"user_id": 1},
        "list_text_shortcuts": {},
        "get_text_shortcut": {"shortcut_id": 1},
        "get_codes": {"matter_id": MATTER},
    }

    def __init__(self, vendor: FakeVendor, client: ClientSession, home: str) -> None:
        self.server = server.mcp
        self.client = client
        self.vendor = vendor
        self.mutations = vendor.mutations
        self.stdio_env = {
            "HOME": home,
            "USERPROFILE": home,
            "PYTHONPATH": str(REPO_ROOT),
            "PYTHONDONTWRITEBYTECODE": "1",
            "ROCKETMATTER_MCP_USE_KEYRING": "0",
            "PYTHON_KEYRING_BACKEND": "keyring.backends.null.Keyring",
        }
        if "SYSTEMROOT" in os.environ:
            self.stdio_env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]

    async def call(self, name: str, arguments: dict | None = None):
        return await self.client.call_tool(name, arguments or {})

    async def error_probe(self, code: str, marker: str) -> str:
        """Simulate one vendor failure and return the public error text."""
        status, tool, arguments = _PROBES[code]
        if status is None:
            self.vendor.failure = requests.Timeout(f"{marker} https://vendor.invalid")
        else:
            self.vendor.failure = (
                status,
                {"message": marker, "detail": f"Authorization: Bearer {marker}"},
                {"Retry-After": "7", "X-Vendor-Trace": marker},
            )
        try:
            result = await self.call(tool, arguments)
        finally:
            self.vendor.failure = None
        assert result.is_error, f"{code} probe did not fail"
        assert isinstance(result.content[0], types.TextContent)
        return result.content[0].text


@asynccontextmanager
async def offline_server(monkeypatch, home: str):
    vendor = FakeVendor()
    monkeypatch.setattr(server, "_c", vendor.client)
    async with InMemoryTransport(server.mcp) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            yield OfflineServer(vendor, session, home)


@pytest.fixture
def offline(monkeypatch, tmp_path):
    """Factory for an ``OfflineServer`` context; use inside ``asyncio.run``."""
    return lambda: offline_server(monkeypatch, str(tmp_path))


@pytest.fixture
def gold_adapter(monkeypatch, tmp_path):
    """Adapter consumed by ``tests/test_gold_standard_contract.py``."""

    @asynccontextmanager
    async def factory(_contract):
        async with offline_server(monkeypatch, str(tmp_path)) as app:
            yield app

    return factory


@pytest.fixture
def configure(monkeypatch):
    """Configure the setup wizard with synthetic credentials and token exchange."""
    from unittest.mock import Mock

    from rocketmatter_mcp.setup import oauth_flow as setup_flow

    monkeypatch.setattr(setup_flow.sys, "argv", ["setup"])

    def configure(redirect):
        for key in ("API_KEY", "CLIENT_ID", "CLIENT_SECRET"):
            monkeypatch.setenv("ROCKETMATTER_" + key, "dummy")
        monkeypatch.setenv("ROCKETMATTER_REDIRECT_URI", redirect)
        monkeypatch.setattr(setup_flow.credentials, "set_secret", lambda *a: "keyring")
        monkeypatch.setattr(setup_flow.credentials, "delete_secret", lambda *a: None)
        exchange = Mock(return_value={"access_token": "dummy"})
        monkeypatch.setattr(setup_flow, "exchange_code", exchange)
        return exchange

    return configure


@pytest.fixture
def callback_http(monkeypatch):
    """Feed HTTP bytes to the real callback handler without a listening port."""
    from io import BytesIO
    from types import SimpleNamespace
    from unittest.mock import Mock

    from rocketmatter_mcp import oauth_callback

    class MemoryServer:
        def __init__(self, address, handler):
            self.address = address
            self.handler = handler
            self.pending = []
            self.responses = []
            self.closed = False
            self.now = 0

        def handle_request(self):
            assert not self.closed
            if not self.pending:
                # Advance only the listener's clock so invalid responses time out.
                self.now += 180
                return
            path = self.pending.pop(0)
            request = f"GET {path} HTTP/1.0\r\nHost: {self.address[0]}\r\n\r\n"
            connection = Mock()
            connection.makefile.return_value = BytesIO(request.encode("ascii"))
            output = BytesIO()
            connection.sendall.side_effect = output.write
            self.handler(connection, ("127.0.0.1", 12345), self)
            self.responses.append(output.getvalue())

        def server_close(self):
            self.closed = True

    listeners = []

    def listen(address, handler):
        server = MemoryServer(address, handler)
        listeners.append(server)
        return server

    monkeypatch.setattr(oauth_callback, "HTTPServer", listen)
    clock = SimpleNamespace(monotonic=lambda: listeners[-1].now)
    monkeypatch.setattr(oauth_callback, "time", clock)
    return listeners
