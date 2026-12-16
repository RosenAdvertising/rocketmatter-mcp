<p align="center"><a href="https://rosenadvertising.com/datalink/?utm_source=github&utm_medium=readme-banner&utm_campaign=rocketmatter-mcp"><img src="https://image.rosenadvertising.com/datalink/readme-banner-v2.png" alt="Ask about hosting with DataLink by Rosen Advertising." width="100%"></a></p>

# Rocket Matter MCP server

Ask your Model Context Protocol (MCP) client, “Show me the first two invoices in Rocket Matter.”

```text
list_invoices(page=1, page_size=2)
```

Result (synthetic data):

```json
{
  "page": 1,
  "pageSize": 2,
  "totalCount": 201,
  "totalPages": 101,
  "meta": {
    "returned": 2,
    "requested_limit": 2,
    "has_more": true,
    "next": { "page": 2, "page_size": 2 }
  },
  "items": [
    {
      "id": "inv-0001",
      "invoiceNumber": "0001",
      "matterId": "matter-1001",
      "invoiceDate": "2026-11-21",
      "dueDate": "2026-11-21",
      "total": 1000.0
    },
    {
      "id": "inv-0002",
      "invoiceNumber": "0002",
      "matterId": "matter-1002",
      "invoiceDate": "2026-11-21",
      "dueDate": "2026-11-21",
      "total": 1000.0
    }
  ]
}
```

[![CI](https://github.com/RosenAdvertising/rocketmatter-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/RosenAdvertising/rocketmatter-mcp/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/rocketmatter-mcp.svg)](https://pypi.org/project/rocketmatter-mcp/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## What it does

This [MCP server](https://modelcontextprotocol.io) connects your firm’s client to [Rocket Matter](https://rocketmatter.com) through the ProfitSolv LCS `/v1` Integration API.

- Look up matters, clients and contacts, and create, update or delete them.
- Log, edit and delete time entries and expenses.
- List, create, update and delete invoices, and list and record payments.
- Review billing for one matter and age the firm's receivables net of partial payments.
- List bank transactions for a matter or bank, plus documents, users and UTBMS codes.

The server signs in with scoped OAuth instead of a password, so it does not log you out of your Rocket Matter browser session. Credentials stay on the machine that runs the server.

## Scope and limits

**43 live tools** (21 read · 15 write · 7 delete) + **43 unavailable operations** · 3 prompts · 6 fixed resources · 1 URI template.

- **What it can change.** It can create, update and delete matters, clients, contacts, time entries, expenses, invoices and bank transactions, and it can record payments. An update overwrites the fields you name. Deleted records have no restore tool here, and a recorded payment has no tool that removes it.
- **What it only reads.** Documents (metadata list), users, text shortcuts and UTBMS codes.
- **Unavailable operations.** The LCS `/v1` API does not offer 43 operations that earlier releases registered as tools. They are no longer registered and are listed under [Unavailable operations](#unavailable-operations) with the nearest alternative.
- **Features with no tools.** Tasks, calendar and trust accounting were never tools, because the API has no endpoints for them. The same goes for timers, tags, rates, firm roles, tax and discount settings, phone messages, internal chat, workflow, reports, recurring billing, matter templates and court rules.
- **Pages.** Every list tool returns one page. `page` starts at 1 and `page_size` defaults to 25 with a maximum of 200. Most responses carry `totalCount` and `totalPages`. Read through `totalPages` before totalling anything, or label the figure partial. For `list_documents`, stop when the returned list is shorter than `page_size`. Filter invoices, payments, expenses, contacts, documents, users and text shortcuts locally.
- **Page metadata.** `meta` reports how many rows came back, the requested limit and whether another page exists. If `has_more` is `null`, try `next` to check. If `truncated` is true, the server capped an oversized page and totals are partial. For `list_documents`, the metadata is in structured content and the text result remains a list.
- **First-page resources.** `rocketmatter://users` and `rocketmatter://clients` return the first page only, up to 100 records. A firm with more than 100 users needs `list_users` for the rest.
- **Scopes.** The connected Rocket Matter user's permissions apply to every call. Text shortcuts need a scope some integrations lack; without it both text shortcut tools return `PERMISSION_DENIED`.
- **Retries.** Requests time out after 30 seconds. The server repeats a request once, only after refreshing an expired token, and never retries a rate-limited or failed request.
- **Protocol.** MCP specification 2026-07-28 over stdio by default, with an opt-in stateless Streamable HTTP mode. Built on the `mcp` Python SDK, version 2.3 or later and below 3.

The 0.5.0 release on PyPI predates HTTP mode and still registers the unavailable operations as tools. Install from source for the 0.6.0 behaviour described here.

## Install

Requirements:

- Python 3.10 or later.
- A Rocket Matter account and a registered OAuth integration for the ProfitSolv LCS Integration API: an API key, an OAuth client ID and a client secret.
- An MCP client. Setup blocks for four clients are under [Connect a client](#connect-a-client).

Install [uv](https://docs.astral.sh/uv/), then clone the repository and install its locked dependencies:

```bash
git clone https://github.com/RosenAdvertising/rocketmatter-mcp.git
cd rocketmatter-mcp
uv sync --locked
```

### Configuration

Before setup, the firm must register `http://127.0.0.1:8771/callback` as an OAuth redirect with Rocket Matter / ProfitSolv. To use another port, set `ROCKETMATTER_REDIRECT_URI` to the exact registered HTTP loopback URI (`127.0.0.1`, explicit port and callback path). `localhost`, IPv6 and external callbacks are rejected. Then run the setup command:

```bash
uv run rocketmatter-mcp-setup
```

The wizard:

1. Stores the integration's API key, OAuth client ID and client secret in your operating system's keyring (with a private file fallback).
2. Binds the configured local callback before printing the authorization URL. Open that URL in your browser and click Allow.
3. Receives the callback locally and checks the session's random `state` before exchanging the code. It stops if the port is occupied or consent times out.
4. Atomically caches access and refresh tokens in `~/.rocketmatter-mcp/tokens.json`, created with mode `0600` before any secret bytes are written.

Authorization codes are never accepted in command-line arguments or environment variables. The callback handles them automatically.

After that, the server refreshes its own access token with the long-lived refresh token, with no browser and no password, so you are not prompted again unless the refresh token is revoked.

Server messages that say to run `rocketmatter-mcp-setup` mean `uv run rocketmatter-mcp-setup` from your clone.

The server reads these variables, which you can also set in its environment. Use placeholders such as `<your-api-key>` in any file you share.

| Variable                       | Required             | Default                               | Purpose                                                                                               |
| ------------------------------ | -------------------- | ------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| `ROCKETMATTER_API_KEY`         | Yes (saved by setup) | Credential store                      | Integration API key, sent as the `X-Api-Key` header.                                                  |
| `ROCKETMATTER_CLIENT_ID`       | Yes (saved by setup) | Credential store                      | OAuth client ID, used for the code exchange and token refresh.                                        |
| `ROCKETMATTER_CLIENT_SECRET`   | Yes (saved by setup) | Credential store                      | OAuth client secret, used for the code exchange and token refresh.                                    |
| `ROCKETMATTER_BASE_URL`        | No                   | `https://app.rocketmatter.net`        | OAuth host. Only this host is accepted.                                                               |
| `ROCKETMATTER_API_BASE_URL`    | No                   | The approved ProfitSolv LCS data host | The LCS `/v1` data host. See [Endpoint configuration](#endpoint-configuration).                       |
| `ROCKETMATTER_REDIRECT_URI`    | No                   | `http://127.0.0.1:8771/callback`      | OAuth redirect URI used by setup; must match the redirect registered with the vendor.                 |
| `ROCKETMATTER_MCP_USE_KEYRING` | No                   | `1`                                   | Set to `0` to skip the operating system keyring and use the environment and the `.env` file fallback. |

## Connect a client

Each block runs the same stdio command. Replace `/absolute/path/to/rocketmatter-mcp` with the path of your clone. Credentials come from the setup command, so no secret goes in a client file.

### Claude Desktop

Add the server to `claude_desktop_config.json` (`~/Library/Application Support/Claude/` on macOS, `%APPDATA%\Claude\` on Windows), then restart Claude Desktop:

```json
{
  "mcpServers": {
    "rocketmatter": {
      "command": "uv",
      "args": [
        "run",
        "--locked",
        "--directory",
        "/absolute/path/to/rocketmatter-mcp",
        "rocketmatter-mcp"
      ]
    }
  }
}
```

### Claude Code

```bash
claude mcp add rocketmatter -- uv run --locked --directory /absolute/path/to/rocketmatter-mcp rocketmatter-mcp
```

### Cursor

Add the server to `.cursor/mcp.json` in your project, or to `~/.cursor/mcp.json` for every project:

```json
{
  "mcpServers": {
    "rocketmatter": {
      "command": "uv",
      "args": [
        "run",
        "--locked",
        "--directory",
        "/absolute/path/to/rocketmatter-mcp",
        "rocketmatter-mcp"
      ]
    }
  }
}
```

### Codex

Add the server to `~/.codex/config.toml`:

```toml
[mcp_servers.rocketmatter]
command = "uv"
args = ["run", "--locked", "--directory", "/absolute/path/to/rocketmatter-mcp", "rocketmatter-mcp"]
```

Any other stdio MCP client uses the same command and arguments.

## Verify

```bash
uv run rocketmatter-mcp-verify
```

This contacts Rocket Matter: it refreshes the access token if needed and reads one user record. A pass prints `✓ Authenticated — ProfitSolv LCS /v1 Integration API reachable` and the number of firm users. A failure prints `✗ Verification failed.` with the next step and exits with status 1.

## Tools

43 live tools. Class is R for read, W for write and D for delete, matching the MCP annotations each tool carries.

| Tool                  | Class | What it does                                                          |
| --------------------- | ----- | --------------------------------------------------------------------- |
| `list_matters`        | R     | One page of matters. Vendor-side filters: `client_id`, `matter_name`. |
| `get_matter`          | R     | One matter by GUID.                                                   |
| `create_matter`       | W     | Create a matter. Requires `clientId` in `fields_json`.                |
| `update_matter`       | W     | Overwrite the named fields of a matter.                               |
| `delete_matter`       | D     | Delete a matter.                                                      |
| `list_clients`        | R     | One page of clients. Vendor-side filters: `name`, `display_name`.     |
| `get_client`          | R     | One client by GUID.                                                   |
| `create_client`       | W     | Create a client. Requires `name` in `fields_json`.                    |
| `update_client`       | W     | Overwrite the named fields of a client.                               |
| `delete_client`       | D     | Delete a client.                                                      |
| `list_contacts`       | R     | One page of contacts. No vendor-side filter.                          |
| `get_contact`         | R     | One contact by GUID.                                                  |
| `create_contact`      | W     | Create a contact.                                                     |
| `update_contact`      | W     | Overwrite the named fields of a contact.                              |
| `delete_contact`      | D     | Delete a contact.                                                     |
| `list_time_entries`   | R     | One page of time entries. Vendor-side filter: `matter_id`.            |
| `get_time_entry`      | R     | One time entry by GUID.                                               |
| `create_time_entry`   | W     | Create a time entry. Requires `matterId` in `fields_json`.            |
| `update_time_entry`   | W     | Overwrite the named fields of a time entry.                           |
| `delete_time_entry`   | D     | Delete a time entry.                                                  |
| `list_expenses`       | R     | One page of expense cards, firm-wide. No vendor-side filter.          |
| `get_expense`         | R     | One expense card by GUID.                                             |
| `create_expense`      | W     | Create an expense card. Requires `matterId` in `fields_json`.         |
| `update_expense`      | W     | Overwrite the named fields of an expense card.                        |
| `delete_expense`      | D     | Delete an expense card.                                               |
| `list_invoices`       | R     | One page of invoices, firm-wide. No vendor-side filter.               |
| `get_invoice`         | R     | One invoice by GUID.                                                  |
| `create_invoice`      | W     | Create an invoice from a `/v1` invoice body.                          |
| `update_invoice`      | W     | Overwrite the named fields of an invoice.                             |
| `delete_invoice`      | D     | Delete an invoice.                                                    |
| `list_payments`       | R     | One page of invoice payments. No vendor-side filter.                  |
| `create_payment`      | W     | Record an invoice payment. A repeated call records a second payment.  |
| `list_transactions`   | R     | One page of bank transactions for one matter or one bank.             |
| `get_transaction`     | R     | One bank transaction by GUID.                                         |
| `create_transaction`  | W     | Post a bank deposit or withdrawal. A repeated call posts again.       |
| `update_transaction`  | W     | Overwrite the named fields of a bank transaction.                     |
| `delete_transaction`  | D     | Delete a bank transaction.                                            |
| `list_documents`      | R     | One page of document metadata as a bare list.                         |
| `list_users`          | R     | One page of firm users with email, roles, default rate and status.    |
| `get_user`            | R     | One firm user by integer ID.                                          |
| `list_text_shortcuts` | R     | One page of text shortcuts. Needs the text shortcut scope.            |
| `get_text_shortcut`   | R     | One text shortcut by integer ID. Needs the same scope.                |
| `get_codes`           | R     | UTBMS task and activity codes of one matter, combined.                |

## Prompts

| Prompt                       | Arguments                                  | What it does                                                                                                          |
| ---------------------------- | ------------------------------------------ | --------------------------------------------------------------------------------------------------------------------- |
| `matter_billing_review`      | `matter_id`                                | Reviews unbilled time, expenses, invoices and applied payments for one matter, paging each list through `totalPages`. |
| `new_matter_intake`          | `client_id`, `client_name` (both optional) | Finds the client, asks for approval, then creates a matter and reads it back.                                         |
| `accounts_receivable_review` | `as_of_date` (optional, `YYYY-MM-DD`)      | Ages open balances net of partial payments as of the selected date, across every page of invoices and payments.       |

Each prompt tells the model how to page, and to label any figure from an incomplete read as partial.

## Resources

| Resource                          | What it provides                                                                                                                            |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `rocketmatter://capabilities`     | JSON generated from the registry: every live tool with its class, group and paging, plus prompts, resources and the unavailable operations. |
| `rocketmatter://guide/workflows`  | Markdown guide: ID lookups, vendor-side and local filters, paging rules and short recipes.                                                  |
| `rocketmatter://reference/safety` | Markdown reference: sign-in model, tool classes, error codes, retry and logging behaviour, and each unavailable operation.                  |
| `rocketmatter://security-notes`   | The earlier address of the safety reference. Returns the same text.                                                                         |
| `rocketmatter://users`            | Firm users and timekeepers, first page only, up to 100. Calls Rocket Matter.                                                                |
| `rocketmatter://clients`          | Firm clients, first page only, up to 100. Calls Rocket Matter.                                                                              |

The first four make no Rocket Matter call.

## Resource template

| Resource URI                     | What it provides                                              |
| -------------------------------- | ------------------------------------------------------------- |
| `rocketmatter://schema/{entity}` | Local JSON with write arguments, known fields and ID formats. |

Use `matters`, `clients`, `contacts`, `time-entries`, `expenses`, `invoices`, `payments` or `transactions` for `{entity}`. For example, `rocketmatter://schema/matters` describes the client GUID needed to open a matter. These references are partial. An empty field list means the vendor’s requirements are unknown here.

For writes, pass a JSON object encoded as a string in `fields_json`. Keep the record’s own `id` and tool arguments outside that object. Related fields such as `clientId` belong inside it.

## Unavailable operations

The LCS `/v1` API does not offer these 43 operations. Earlier releases registered each one as a tool that always returned an error. They are no longer registered, so an MCP client does not see them. The same list is served in `rocketmatter://capabilities` and `rocketmatter://reference/safety`.

| Operation                       | Why it is unavailable                                                 | Nearest alternative                                                                                         |
| ------------------------------- | --------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `approve_invoice`               | The two-step billing flow belongs to the legacy session API, not /v1. | Approve or generate the invoice in the Rocket Matter web app.                                               |
| `create_ap_bill`                | The /v1 API has no accounts payable endpoints.                        | Manage bills, vendors and vendor payments in the Rocket Matter web app.                                     |
| `create_ap_payment`             | The /v1 API has no accounts payable endpoints.                        | Manage bills, vendors and vendor payments in the Rocket Matter web app.                                     |
| `create_ap_vendor`              | The /v1 API has no accounts payable endpoints.                        | Manage bills, vendors and vendor payments in the Rocket Matter web app.                                     |
| `delete_ap_bill`                | The /v1 API has no accounts payable endpoints.                        | Manage bills, vendors and vendor payments in the Rocket Matter web app.                                     |
| `delete_document`               | The /v1 documents endpoint only lists documents.                      | `list_documents` returns document metadata; manage the file itself in the Rocket Matter web app.            |
| `generate_invoice`              | The two-step billing flow belongs to the legacy session API, not /v1. | `create_invoice` accepts a /v1 invoice body.                                                                |
| `get_activity_codes`            | The /v1 API returns task and activity codes as one combined list.     | `get_codes` returns the combined UTBMS list for a matter.                                                   |
| `get_ap_bill`                   | The /v1 API has no accounts payable endpoints.                        | Manage bills, vendors and vendor payments in the Rocket Matter web app.                                     |
| `get_ap_payment_status`         | The /v1 API has no accounts payable endpoints.                        | Manage bills, vendors and vendor payments in the Rocket Matter web app.                                     |
| `get_ap_vendor`                 | The /v1 API has no accounts payable endpoints.                        | Manage bills, vendors and vendor payments in the Rocket Matter web app.                                     |
| `get_client_labels`             | The /v1 API has no lookup or default-value endpoints.                 | `get_client` shows the fields an existing client carries.                                                   |
| `get_client_suggestions`        | The /v1 API has no lookup or default-value endpoints.                 | `list_clients` filters clients by name on the vendor side.                                                  |
| `get_document_default_app`      | The /v1 documents endpoint only lists documents.                      | `list_documents` returns document metadata; open, upload or download the file in the Rocket Matter web app. |
| `get_document_download_url`     | The /v1 documents endpoint only lists documents.                      | `list_documents` returns document metadata; open, upload or download the file in the Rocket Matter web app. |
| `get_document_upload_url`       | The /v1 documents endpoint only lists documents.                      | `list_documents` returns document metadata; open, upload or download the file in the Rocket Matter web app. |
| `get_ebilling_defaults`         | The /v1 API has no lookup or default-value endpoints.                 | `get_codes` returns the UTBMS codes a matter uses.                                                          |
| `get_expense_lookups`           | The /v1 API has no lookup or default-value endpoints.                 | `get_expense` shows the fields an existing expense carries.                                                 |
| `get_firm_summary`              | The /v1 API has no summary or report endpoints.                       | Read `list_invoices` and `list_payments` through totalPages and total them locally.                         |
| `get_hard_cost_expense_lookups` | The /v1 API has no lookup or default-value endpoints.                 | `get_expense` shows the fields an existing expense carries.                                                 |
| `get_invoice_allocations`       | The two-step billing flow belongs to the legacy session API, not /v1. | Read `list_invoices` and `list_payments` and match payments to invoices locally.                            |
| `get_invoice_lookups`           | The /v1 API has no lookup or default-value endpoints.                 | `get_invoice` shows the fields an existing invoice carries.                                                 |
| `get_invoice_payment_lookups`   | The /v1 API has no lookup or default-value endpoints.                 | `list_payments` shows the fields existing payments carry.                                                   |
| `get_matter_labels`             | The /v1 API has no lookup or default-value endpoints.                 | `get_matter` shows the fields an existing matter carries.                                                   |
| `get_matter_type_workflow`      | The /v1 API has no lookup or default-value endpoints.                 | Review matter-type workflows in the Rocket Matter web app.                                                  |
| `get_new_contact_defaults`      | The /v1 API has no lookup or default-value endpoints.                 | `get_contact` shows the fields an existing contact carries.                                                 |
| `get_new_expense_lookups`       | The /v1 API has no lookup or default-value endpoints.                 | `get_expense` shows the fields an existing expense carries.                                                 |
| `get_new_invoice_lookups`       | The /v1 API has no lookup or default-value endpoints.                 | `get_invoice` shows the fields an existing invoice carries.                                                 |
| `get_new_matter_defaults`       | The /v1 API has no lookup or default-value endpoints.                 | `get_matter` shows the fields an existing matter carries.                                                   |
| `get_new_matter_definition`     | The /v1 API has no lookup or default-value endpoints.                 | `get_matter` shows the fields an existing matter carries.                                                   |
| `get_task_codes`                | The /v1 API returns task and activity codes as one combined list.     | `get_codes` returns the combined UTBMS list for a matter.                                                   |
| `get_time_entry_lookups`        | The /v1 API has no lookup or default-value endpoints.                 | `get_time_entry` shows the fields an existing time entry carries.                                           |
| `get_time_grid_lookups`         | The /v1 API has no lookup or default-value endpoints.                 | `list_time_entries` returns the entries a time grid would show.                                             |
| `get_transaction_lookups`       | The /v1 API has no lookup or default-value endpoints.                 | `get_transaction` shows the fields an existing transaction carries.                                         |
| `list_ap_bills`                 | The /v1 API has no accounts payable endpoints.                        | Manage bills, vendors and vendor payments in the Rocket Matter web app.                                     |
| `list_ap_payments`              | The /v1 API has no accounts payable endpoints.                        | Manage bills, vendors and vendor payments in the Rocket Matter web app.                                     |
| `list_ap_vendors`               | The /v1 API has no accounts payable endpoints.                        | Manage bills, vendors and vendor payments in the Rocket Matter web app.                                     |
| `list_banks`                    | The /v1 API has no bank or chart-of-accounts listing.                 | Copy the bank ID from the Rocket Matter web app; `list_transactions` accepts it.                            |
| `list_billable_items`           | The two-step billing flow belongs to the legacy session API, not /v1. | `list_time_entries` filters by matter; `list_expenses` is filtered locally.                                 |
| `list_chart_of_accounts`        | The /v1 API has no bank or chart-of-accounts listing.                 | Review the chart of accounts in the Rocket Matter web app.                                                  |
| `list_timekeepers`              | The /v1 API has no summary or report endpoints.                       | `list_users` returns the firm's people; total `list_time_entries` locally for hours.                        |
| `update_ap_bill`                | The /v1 API has no accounts payable endpoints.                        | Manage bills, vendors and vendor payments in the Rocket Matter web app.                                     |
| `update_ap_vendor`              | The /v1 API has no accounts payable endpoints.                        | Manage bills, vendors and vendor payments in the Rocket Matter web app.                                     |

## Safety

Every tool sets the four standard MCP annotation hints (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`), so a host can decide which calls to ask you about. The hints describe what a tool does. They are not access control: the connected Rocket Matter user's permissions are, and your MCP client's own approval settings still apply.

- Updates overwrite the fields you name, and deleted records have no restore tool here.
- `create_payment` and `create_transaction` post money. A repeated call posts again.
- After a timeout on a write, the outcome is unknown. Read the record before repeating the write.
- The prompts ask the model to show the planned change and wait for your approval before a write.

### HTTP mode

Stdio is the default. Set `ROCKETMATTER_MCP_TRANSPORT=streamable-http` to serve the stateless Streamable HTTP transport from MCP specification 2026-07-28 at `/mcp`. Each request stands alone: no initialization handshake and no `Mcp-Session-Id`. Clients on earlier protocol versions are served on the same endpoint.

> **Security: this endpoint has no authentication and no TLS.** Anyone who can reach the port can run every tool, including write and delete tools, with this server's vendor credentials. Keep the default loopback bind (`127.0.0.1`), or put the server behind an authenticating TLS proxy on a private network. `ROCKETMATTER_MCP_ALLOWED_HOSTS` and `ROCKETMATTER_MCP_ALLOWED_ORIGINS` protect against browser DNS rebinding, not against direct callers. A proxy in front of it needs connection and idle timeouts: a legacy-style `GET /mcp` with `Accept: text/event-stream` holds a stream open until the client disconnects.

| Variable                           | Default     | Purpose                                                                                                                                                    |
| ---------------------------------- | ----------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ROCKETMATTER_MCP_TRANSPORT`       | `stdio`     | `stdio` or `streamable-http`.                                                                                                                              |
| `ROCKETMATTER_MCP_HOST`            | `127.0.0.1` | Bind address. `127.0.0.1`, `localhost` and `::1` use the SDK's built-in Host and Origin checks; any other value requires `ROCKETMATTER_MCP_ALLOWED_HOSTS`. |
| `PORT`                             | `8080`      | Port; must be an integer.                                                                                                                                  |
| `ROCKETMATTER_MCP_ALLOWED_HOSTS`   | unset       | Comma-separated `Host` header values accepted on a non-loopback bind, such as `mcp.example.com:8080` or `mcp.example.com:*`.                               |
| `ROCKETMATTER_MCP_ALLOWED_ORIGINS` | unset       | Comma-separated `Origin` values accepted on a non-loopback bind, such as `https://client.example.com`. Requests without an `Origin` header are accepted.   |

Rocket Matter credentials come from the same configuration as stdio (see [Configuration](#configuration)), never from the request.

```bash
ROCKETMATTER_MCP_TRANSPORT=streamable-http PORT=8080 uv run --locked rocketmatter-mcp
```

Point the MCP client at `http://127.0.0.1:8080/mcp`. Responses use the SDK's default streaming mode, so a client that disconnects cancels its request.

### Error handling

A failed tool call returns an MCP error result (`isError`). Every expected failure has one shape: a code, what happened, then the next step. The server never passes a Rocket Matter response body, a request URL or a credential back to the client.

| Code                | When                                                                                                                      | Example message                                                                                                                                                                                |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `AUTH_FAILED`       | Setup is missing or incomplete, or Rocket Matter rejected the authorization after one automatic token refresh.            | "AUTH_FAILED: Missing ROCKETMATTER_API_KEY. Run rocketmatter-mcp-setup, then restart the MCP server."                                                                                          |
| `PERMISSION_DENIED` | HTTP 403.                                                                                                                 | "PERMISSION_DENIED: The connected Rocket Matter account lacks permission for this action. Ask a firm administrator for access, or re-run rocketmatter-mcp-setup if the authorization expired." |
| `NOT_FOUND`         | HTTP 404. The message names the list tool that supplies the ID.                                                           | "NOT_FOUND: The requested Rocket Matter record was not found. Look up a current ID with list_matters, then retry."                                                                             |
| `VALIDATION_ERROR`  | An argument failed the input schema, `fields_json` was not a JSON object, or Rocket Matter returned HTTP 400, 409 or 422. | "VALIDATION_ERROR: page must be a whole number of at least 1. Correct the arguments, then retry."                                                                                              |
| `RATE_LIMITED`      | HTTP 429. The wait comes from the `Retry-After` header when it is usable.                                                 | "RATE_LIMITED: Rocket Matter rate limit reached and the server did not retry. Wait 8 seconds, then retry."                                                                                     |
| `UPSTREAM_ERROR`    | Any other HTTP error status, or a success status whose body reports a failure.                                            | "UPSTREAM_ERROR: Rocket Matter returned HTTP 503. Retry a read after a short wait; before repeating a write, check whether it applied."                                                        |
| `TIMEOUT`           | A timeout or connection failure. The text differs for reads and writes.                                                   | "TIMEOUT: The connection failed and the outcome of this change is unknown. Check whether it applied before retrying."                                                                          |
| `UNSUPPORTED`       | HTTP 405 or 501, or an operation the LCS `/v1` API does not offer.                                                        | "UNSUPPORTED: The Rocket Matter LCS /v1 API does not offer this operation. Read rocketmatter://reference/safety for the nearest supported alternative."                                        |

Retired and unknown tool names return `UNSUPPORTED` without echoing the name. If a registered tool fails unexpectedly, the server returns `Error executing tool <name>` with no further detail.

Every Rocket Matter request has a 30-second timeout. The server does not retry failed requests and does not follow redirects. On HTTP 401 it refreshes the OAuth access token once and repeats the request.

At startup the server exits with a message on stderr and a non-zero status when `ROCKETMATTER_MCP_TRANSPORT` is neither `stdio` nor `streamable-http`, when `PORT` is not an integer, or when a non-loopback `ROCKETMATTER_MCP_HOST` is set without `ROCKETMATTER_MCP_ALLOWED_HOSTS`.

## Security and privacy

The server sends requests to Rocket Matter and the ProfitSolv data host and returns results to your MCP client. Check your client’s data handling policy before sharing confidential records. The server sends no telemetry. Logs go to stderr and carry fixed reason labels and HTTP status numbers, never tokens, headers, request or response bodies, or record contents.

Report security issues privately using the [security reporting instructions](SECURITY.md).

### Credential storage

By default credentials are stored in your operating system's native secret store
via the cross-platform [`keyring`](https://github.com/jaraco/keyring) library:

| OS      | Backend                                  |
| ------- | ---------------------------------------- |
| macOS   | Keychain                                 |
| Windows | Credential Manager                       |
| Linux   | Secret Service (GNOME Keyring / KWallet) |

With a working keyring backend, secrets are saved under the service name
`rocketmatter-mcp` and are not written to the fallback file.

**File fallback.** On a host with no keyring backend (e.g. a headless Linux box
without Secret Service), or if you set `ROCKETMATTER_MCP_USE_KEYRING=0`, credentials
fall back to a `~/.rocketmatter-mcp/.env` file with `0600` permissions.

On Windows, the file is stored in the user's profile and protected by Windows'
default per-user access rules. On POSIX, files are created with `0600` permissions
and writes fail closed if private permissions cannot be established.

**Read order.** A credential already set in the process environment wins. Otherwise the server reads the OS keyring, then the `.env` file fallback.

### Authentication notes

The server uses the **ProfitSolv LCS `/v1` Integration API** with a scoped OAuth
integration:

- **Consent once** (`/OAuth/authorize` → `Allow`) to obtain an authorization code.
- **Exchange** the code at `{base}/api/ext/auth/token` (`grant_type=authorization_code`)
  for an `access_token` (~5h) + a long-lived `refresh_token`.
- **Data calls** go to the LCS `/v1` host with two headers: `X-Api-Key: <app key>`
  and `X-User-Token: <access token>`.
- **Refresh** (`grant_type=refresh_token`) renews the access token without a password
  login, so the user's Rocket Matter browser session is never bumped.

Hosts are overridable via `ROCKETMATTER_BASE_URL` (the OAuth host; only `https://app.rocketmatter.net` is accepted) and `ROCKETMATTER_API_BASE_URL` (the LCS `/v1` data host; only the two approved ProfitSolv LCS hosts are accepted, see [Endpoint configuration](#endpoint-configuration)).

### Endpoint configuration

OAuth accepts only `https://app.rocketmatter.net`. The data endpoint accepts only
the two exact ProfitSolv LCS production/sandbox hosts listed in
`rocketmatter_mcp/endpoint_validation.py`; arbitrary Azure tenants are rejected.
Both endpoint settings reject userinfo, paths, query strings, fragments and ports
other than 443. A new vendor endpoint requires an allowlist update after verification.
The [public LCS sandbox Swagger document](https://lcs-developer-api-profi-sandbox-gncndgfccdgxdtff.centralus-01.azurewebsites.net/swagger/v1/swagger.json)
identifies the ProfitSolv LCS gateway. The [legacy Rocket Matter reference](https://developer.rocketmatter.com/)
describes a different API; it does not establish additional LCS hosts.

## Troubleshooting

- **`AUTH_FAILED` on every call.** Run `uv run rocketmatter-mcp-setup` again, then restart the MCP server. `uv run rocketmatter-mcp-verify` confirms the result.
- **The server is not listed in the client.** Check that the path in the client block is the absolute path of your clone and that `uv` is on the client's `PATH`. Restart the client after editing its configuration.
- **`RATE_LIMITED`.** The server does not retry on its own. Wait the stated time and ask again; page with a smaller `page_size` if it keeps happening.
- **JSON or "unexpected token" errors in the client.** Something other than the server is writing to stdout. Start the server with the exact command above; it logs to stderr only.
- **`PERMISSION_DENIED` on text shortcuts.** The integration lacks the text shortcut scope. Ask Rocket Matter / ProfitSolv to grant it.
- **A total looks too low.** A list tool returns one page. Compare the pages read with `totalPages` in the response.
- **HTTP mode refuses to start.** A non-loopback `ROCKETMATTER_MCP_HOST` needs `ROCKETMATTER_MCP_ALLOWED_HOSTS`, and `PORT` must be an integer.

## Example requests

> "List my matters"
>
> "Create a client named Acme Holdings"
>
> "Log a time entry on matter `<id>`"
>
> "Age our receivables as of today"
>
> "List the firm's users"

## Development

The test suite runs offline and needs no Rocket Matter account: every Rocket Matter API call is replaced by an in-process test double, and the suite does not read your keyring or your `~/.rocketmatter-mcp` files. It covers the shared contract test in `tests/test_gold_standard_contract.py`, the unavailable-operation roster, billing workflows across several pages including receivables ageing with partial payments, path-identifier validation, error handling, OAuth callback and redirect validation, credential file handling, the setup and verify commands, the stdio server, and the Streamable HTTP transport including the 2026-07-28 wire format, Host and Origin checks and stateless requests.

```bash
uv sync --locked
uv run --locked pytest -q
```

To run only the shared contract, use `uv run --locked pytest -q tests/test_gold_standard_contract.py`. Run `ruff check rocketmatter_mcp tests` with Ruff installed for lint checks.

The default suite passes HTTP requests to the OAuth callback handler in memory. On a host that permits loopback sockets, `uv run --locked pytest -q tests/loopback_integration.py` also checks port ownership and browser callbacks using synthetic credentials.

CI runs the suite on every push and pull request to `main`. Release notes are in [CHANGELOG.md](CHANGELOG.md).

## License

MIT. See [LICENSE](LICENSE).

Built and maintained by [Rosen Advertising](https://rosenadvertising.com/).
Ask about hosting with [DataLink](https://rosenadvertising.com/datalink/?utm_source=github&utm_medium=readme-footer&utm_campaign=rocketmatter-mcp).
