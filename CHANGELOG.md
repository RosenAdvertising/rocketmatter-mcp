# Changelog

## 0.6.0

### Changed

- **Breaking.** The 43 operations the ProfitSolv LCS `/v1` API does not offer are no longer registered as tools. The server now registers 43 live tools (21 read, 15 write, 7 delete). The capabilities resource lists the retired names separately. The safety reference and README give the reason and nearest alternative for each.
- **Breaking.** Tool errors use one shape, `CODE: what happened. What to do next.`, with the codes `AUTH_FAILED`, `PERMISSION_DENIED`, `NOT_FOUND`, `VALIDATION_ERROR`, `RATE_LIMITED`, `UPSTREAM_ERROR`, `TIMEOUT` and `UNSUPPORTED`. Clients that matched the earlier message text need updating.
- The shorter server instructions describe reads, writes, deletes, unavailable features and paging.
- Write bodies now reject reserved keys. Pass the record identifier separately when updating a record. Keep related fields such as `clientId` in `fields_json`.
- The three prompts follow one layout (Goal, Steps, Coverage, Output, Limits), cite calls with named arguments and page invoices, time entries and payments through `totalPages`. `accounts_receivable_review` ages remaining balances net of partial payments.
- `new_matter_intake` no longer requires `client_id` and accepts `client_name` to search for the client first. `accounts_receivable_review` accepts an optional `as_of_date`.
- The descriptions of `rocketmatter://users` and `rocketmatter://clients` state that they return the first page only, up to 100 records.

### Added

- List results include page metadata. Document lists keep their original text format and include metadata in structured content.
- A local write field reference at `rocketmatter://schema/{entity}` and a registry manifest for the stdio server.
- All four standard MCP annotation hints on every tool, plus a title and a description for every argument.
- `rocketmatter://capabilities`, generated from the registry, and `rocketmatter://guide/workflows`.
- `rocketmatter://reference/safety`. `rocketmatter://security-notes` remains and returns the same text.
- README setup blocks for four MCP clients.
- An offline contract test and workflow tests that run against an in-process double of the API. The test suite no longer reads the operating system keyring or local credential files.

### Removed

- The `LCSClient` methods behind the retired operations. Calling a retired method now raises `CapabilityUnavailableError`.
