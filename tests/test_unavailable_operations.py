"""Operations the LCS /v1 API lacks stay out of discovery and stay documented.

The expected tool classes below are typed by hand on purpose: they are the
independent statement of what the server should register, so a tool that
appears, disappears or changes class fails here.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from collections import Counter
from pathlib import Path

import pytest

from rocketmatter_mcp import server
from rocketmatter_mcp.errors import CapabilityUnavailableError
from rocketmatter_mcp.unavailable import UNAVAILABLE

from fake_vendor import FakeVendor

README = (Path(__file__).resolve().parents[1] / "README.md").read_text(
    encoding="utf-8"
)
HINTS = ("readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint")

READS = """list_matters get_matter list_clients get_client list_contacts get_contact
list_time_entries get_time_entry list_expenses get_expense list_invoices get_invoice
list_payments list_transactions get_transaction list_documents list_users get_user
list_text_shortcuts get_text_shortcut get_codes""".split()
CREATES = """create_matter create_client create_contact create_time_entry
create_expense create_invoice""".split()
UPDATES = """update_matter update_client update_contact update_time_entry
update_expense update_invoice update_transaction""".split()
MONEY_POSTS = ["create_payment", "create_transaction"]
DELETES = """delete_matter delete_client delete_contact delete_time_entry
delete_expense delete_invoice delete_transaction""".split()

EXPECTED_HINTS = {
    **dict.fromkeys(READS, (True, False, True, True)),
    **dict.fromkeys(CREATES, (False, False, False, True)),
    **dict.fromkeys(UPDATES, (False, True, True, True)),
    **dict.fromkeys(MONEY_POSTS, (False, True, False, True)),
    **dict.fromkeys(DELETES, (False, True, True, True)),
}
EXPECTED_CLASSES = {
    **dict.fromkeys(READS, "R"),
    **dict.fromkeys(CREATES + UPDATES + MONEY_POSTS, "W"),
    **dict.fromkeys(DELETES, "D"),
}


def run(offline, body):
    async def main():
        async with offline() as app:
            return await body(app)

    return asyncio.run(main())


async def _tools(app) -> dict[str, dict]:
    listed = await app.client.list_tools()
    return {
        tool.name: tool.model_dump(mode="json", by_alias=True) for tool in listed.tools
    }


async def _text(app, uri: str) -> str:
    return (await app.client.read_resource(uri)).contents[0].text


def test_roster_names_43_operations_each_with_reason_and_alternative():
    assert len(UNAVAILABLE) == 43
    for name, (reason, alternative) in UNAVAILABLE.items():
        assert reason.endswith(".") and alternative.endswith("."), name
        # An alternative may point only at tools that are really registered.
        for cited in re.findall(r"`([a-z_]+)`", alternative):
            assert cited in EXPECTED_CLASSES, (name, cited)


def test_discovery_lists_exactly_the_live_tools(offline):
    tools = run(offline, _tools)

    assert set(tools) == set(EXPECTED_CLASSES)
    assert len(tools) == 43
    assert not set(tools) & set(UNAVAILABLE)
    assert Counter(EXPECTED_CLASSES.values()) == {"R": 21, "W": 15, "D": 7}
    assert set(server.TOOL_GROUPS) == set(tools)


def test_read_samples_cover_every_read_and_only_issue_get_requests(offline):
    async def body(app):
        assert set(app.tool_samples) == set(READS)
        for name, args in app.tool_samples.items():
            result = await app.call(name, args)
            assert not result.is_error, name
            if name.startswith("list_"):
                data = (
                    result.structured_content
                    if name == "list_documents"
                    else json.loads(result.content[0].text)
                )
                assert data["meta"]["returned"] == len(data["items"])
                assert data["meta"]["requested_limit"] == args.get("page_size", 25)
        assert len(app.vendor.requests) == len(READS)
        assert {method for method, _, _ in app.vendor.requests} == {"GET"}
        assert not app.mutations

    run(offline, body)


def test_every_live_tool_sets_all_four_hints_as_booleans(offline):
    tools = run(offline, _tools)

    for name, tool in tools.items():
        annotations = tool["annotations"]
        for hint in HINTS:
            assert type(annotations[hint]) is bool, (name, hint)
        assert tuple(annotations[hint] for hint in HINTS) == EXPECTED_HINTS[name], name


def test_no_tool_takes_a_confirm_argument(offline):
    tools = run(offline, _tools)

    for name, tool in tools.items():
        assert "confirm" not in tool["inputSchema"]["properties"], name


def test_every_tool_argument_has_a_description(offline):
    tools = run(offline, _tools)

    for name, tool in tools.items():
        for argument, schema in tool["inputSchema"]["properties"].items():
            assert schema.get("description"), (name, argument)


@pytest.mark.parametrize("name", [*sorted(UNAVAILABLE), "operation_that_never_existed"])
def test_retired_and_unknown_tools_are_unsupported(offline, name, caplog):
    async def body(app):
        result = await app.call(name, {})
        return result, list(app.vendor.requests)

    with caplog.at_level(logging.INFO, logger=server.logger.name):
        result, requests_made = run(offline, body)

    assert result.is_error is True
    text = result.content[0].text
    assert text.startswith("UNSUPPORTED:")
    assert "rocketmatter://reference/safety" in text
    assert name not in text
    expected_log = (server.logger.name, logging.INFO, "tool_failed reason=unsupported")
    assert expected_log in caplog.record_tuples
    assert name not in caplog.text
    assert requests_made == []


@pytest.mark.parametrize("name", sorted(UNAVAILABLE))
def test_client_helper_fails_explicitly_for_a_retired_name(name):
    vendor = FakeVendor()
    client = vendor.client()

    with pytest.raises(CapabilityUnavailableError):
        getattr(client, name)("any", key="value")
    assert vendor.requests == []


def test_client_still_raises_attribute_error_for_unknown_names():
    client = FakeVendor().client()

    with pytest.raises(AttributeError):
        client.operation_that_never_existed
    assert not hasattr(client, "operation_that_never_existed")


def test_an_unavailable_helper_reaches_the_caller_as_unsupported(monkeypatch, offline):
    async def body(app):
        class Delegating:
            def list_matters(self, **_kwargs):
                return app.vendor.client().list_banks()

        monkeypatch.setattr(server, "_c", Delegating)
        return await app.call("list_matters")

    result = run(offline, body)

    assert result.is_error is True
    assert result.content[0].text == (
        "UNSUPPORTED: The Rocket Matter LCS /v1 API does not offer this operation. "
        "Read rocketmatter://reference/safety for the nearest supported alternative."
    )


def test_capabilities_reports_live_tools_and_unavailable_names_separately(offline):
    async def body(app):
        return json.loads(await _text(app, "rocketmatter://capabilities"))

    capabilities = run(offline, body)

    assert capabilities["counts"] == {
        "R": 21,
        "W": 15,
        "D": 7,
        "U": 43,
        "prompts": 3,
        "resources": 6,
    }
    assert capabilities["unavailable"] == sorted(UNAVAILABLE)
    assert {
        name: entry["class"] for name, entry in capabilities["tools"].items()
    } == EXPECTED_CLASSES
    assert not set(capabilities["tools"]) & set(UNAVAILABLE)
    for name, entry in capabilities["tools"].items():
        if name.startswith("list_"):
            assert entry["pagination"]["class"] in {"PG-A", "PG-B"}, name
            assert entry["pagination"]["parameters"] == {
                "page": {"default": 1},
                "page_size": {"default": 25, "maximum": 200},
            }
        else:
            assert entry["pagination"] is None, name


def test_safety_reference_gives_reason_and_alternative_for_each_name(offline):
    async def body(app):
        return (
            await _text(app, "rocketmatter://reference/safety"),
            await _text(app, "rocketmatter://security-notes"),
        )

    safety, alias = run(offline, body)

    assert alias == safety
    for name, (reason, alternative) in UNAVAILABLE.items():
        assert f"| `{name}` | {reason} | {alternative} |" in safety, name
    assert "Tasks, timers, calendar, tags, trust accounting" in safety
    assert len(safety) <= 20_000


def _readme_table(heading: str) -> list[list[str]]:
    section = README.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]
    rows = [line for line in section.splitlines() if line.startswith("| `")]
    return [[cell.strip() for cell in row.strip("|").split(" | ")] for row in rows]


def test_readme_unavailable_table_matches_the_roster_word_for_word():
    rows = _readme_table("Unavailable operations")

    assert {row[0].strip("`"): (row[1], row[2]) for row in rows} == UNAVAILABLE
    assert len(rows) == 43


def test_readme_tool_table_and_count_line_match_the_registry(offline):
    tools = run(offline, _tools)
    rows = _readme_table("Tools")

    assert {row[0].strip("`"): row[1] for row in rows} == EXPECTED_CLASSES
    assert set(tools) == {row[0].strip("`") for row in rows}
    assert (
        "**43 live tools** (21 read · 15 write · 7 delete) + "
        "**43 unavailable operations** · 3 prompts · 6 fixed resources · 1 URI template."
    ) in README


def test_readme_prompt_and_resource_tables_match_the_registry(offline):
    async def body(app):
        prompts = await app.client.list_prompts()
        resources = await app.client.list_resources()
        return (
            {prompt.name for prompt in prompts.prompts},
            {str(resource.uri) for resource in resources.resources},
        )

    prompts, resources = run(offline, body)

    assert {row[0].strip("`") for row in _readme_table("Prompts")} == prompts
    assert {row[0].strip("`") for row in _readme_table("Resources")} == resources


def test_write_template_covers_only_live_writes_and_never_contacts_vendor(offline):
    async def body(app):
        listing = await app.client.list_resource_templates()
        (template,) = listing.resource_templates
        assert template.uri_template == "rocketmatter://schema/{entity}"
        assert template.mime_type == "application/json"
        assert _readme_table("Resource template")[0][0] == f"`{template.uri_template}`"
        tools = await _tools(app)
        writes = {name for name, kind in EXPECTED_CLASSES.items() if kind == "W"}
        entities = {server.TOOL_GROUPS[name].replace("_", "-") for name in writes}
        seen = set()
        for entity in entities:
            uri = template.uri_template.format(entity=entity)
            data = json.loads(await _text(app, uri))
            assert data["entity"] == entity and data["tools"]
            for name, parameters in data["tools"].items():
                assert set(parameters) == set(tools[name]["inputSchema"]["properties"])
                seen.add(name)
            if entity == "matters":
                assert data["fields_json"]["known_required_on_create"] == ["clientId"]
        assert seen == writes
        with pytest.raises(server.MCPError, match="Unknown entity"):
            await _text(app, "rocketmatter://schema/tasks")
        assert not app.vendor.requests

    run(offline, body)


@pytest.mark.parametrize("key", ["self", "id", "invoice_id", "fields_json"])
def test_reserved_write_fields_are_rejected_locally(offline, key):
    async def body(app):
        args = {"invoice_id": "inv-0001", "fields_json": json.dumps({key: "value"})}
        result = await app.call("update_invoice", args)
        assert result.is_error
        assert result.content[0].text.startswith("VALIDATION_ERROR: fields_json")
        assert app.vendor.requests == []

    run(offline, body)
