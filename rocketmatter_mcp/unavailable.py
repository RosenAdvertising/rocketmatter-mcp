"""Operations the ProfitSolv LCS ``/v1`` Integration API does not offer.

None of these names is registered as an MCP tool. The roster is published in
``rocketmatter://capabilities`` and ``rocketmatter://reference/safety`` and in
the README, so a caller can see what is missing and what to use instead.

Each entry maps the operation name to ``(reason, nearest alternative)``.
"""

_BILLING = "The two-step billing flow belongs to the legacy session API, not /v1."
_BANKING = "The /v1 API has no bank or chart-of-accounts listing."
_DOCUMENTS = "The /v1 documents endpoint only lists documents."
_SUMMARY = "The /v1 API has no summary or report endpoints."
_CODES = "The /v1 API returns task and activity codes as one combined list."
_LOOKUPS = "The /v1 API has no lookup or default-value endpoints."
_PAYABLE = "The /v1 API has no accounts payable endpoints."

_WEB_BILLING = "Approve or generate the invoice in the Rocket Matter web app."
_WEB_PAYABLE = (
    "Manage bills, vendors and vendor payments in the Rocket Matter web app."
)
_WEB_DOCUMENTS = (
    "`list_documents` returns document metadata; open, upload or download the "
    "file in the Rocket Matter web app."
)

UNAVAILABLE = {
    "approve_invoice": (_BILLING, _WEB_BILLING),
    "create_ap_bill": (_PAYABLE, _WEB_PAYABLE),
    "create_ap_payment": (_PAYABLE, _WEB_PAYABLE),
    "create_ap_vendor": (_PAYABLE, _WEB_PAYABLE),
    "delete_ap_bill": (_PAYABLE, _WEB_PAYABLE),
    "delete_document": (
        _DOCUMENTS,
        "`list_documents` returns document metadata; manage the file itself in "
        "the Rocket Matter web app.",
    ),
    "generate_invoice": (
        _BILLING,
        "`create_invoice` accepts a /v1 invoice body.",
    ),
    "get_activity_codes": (
        _CODES,
        "`get_codes` returns the combined UTBMS list for a matter.",
    ),
    "get_ap_bill": (_PAYABLE, _WEB_PAYABLE),
    "get_ap_payment_status": (_PAYABLE, _WEB_PAYABLE),
    "get_ap_vendor": (_PAYABLE, _WEB_PAYABLE),
    "get_client_labels": (
        _LOOKUPS,
        "`get_client` shows the fields an existing client carries.",
    ),
    "get_client_suggestions": (
        _LOOKUPS,
        "`list_clients` filters clients by name on the vendor side.",
    ),
    "get_document_default_app": (_DOCUMENTS, _WEB_DOCUMENTS),
    "get_document_download_url": (_DOCUMENTS, _WEB_DOCUMENTS),
    "get_document_upload_url": (_DOCUMENTS, _WEB_DOCUMENTS),
    "get_ebilling_defaults": (
        _LOOKUPS,
        "`get_codes` returns the UTBMS codes a matter uses.",
    ),
    "get_expense_lookups": (
        _LOOKUPS,
        "`get_expense` shows the fields an existing expense carries.",
    ),
    "get_firm_summary": (
        _SUMMARY,
        "Read `list_invoices` and `list_payments` through totalPages and total "
        "them locally.",
    ),
    "get_hard_cost_expense_lookups": (
        _LOOKUPS,
        "`get_expense` shows the fields an existing expense carries.",
    ),
    "get_invoice_allocations": (
        _BILLING,
        "Read `list_invoices` and `list_payments` and match payments to "
        "invoices locally.",
    ),
    "get_invoice_lookups": (
        _LOOKUPS,
        "`get_invoice` shows the fields an existing invoice carries.",
    ),
    "get_invoice_payment_lookups": (
        _LOOKUPS,
        "`list_payments` shows the fields existing payments carry.",
    ),
    "get_matter_labels": (
        _LOOKUPS,
        "`get_matter` shows the fields an existing matter carries.",
    ),
    "get_matter_type_workflow": (
        _LOOKUPS,
        "Review matter-type workflows in the Rocket Matter web app.",
    ),
    "get_new_contact_defaults": (
        _LOOKUPS,
        "`get_contact` shows the fields an existing contact carries.",
    ),
    "get_new_expense_lookups": (
        _LOOKUPS,
        "`get_expense` shows the fields an existing expense carries.",
    ),
    "get_new_invoice_lookups": (
        _LOOKUPS,
        "`get_invoice` shows the fields an existing invoice carries.",
    ),
    "get_new_matter_defaults": (
        _LOOKUPS,
        "`get_matter` shows the fields an existing matter carries.",
    ),
    "get_new_matter_definition": (
        _LOOKUPS,
        "`get_matter` shows the fields an existing matter carries.",
    ),
    "get_task_codes": (
        _CODES,
        "`get_codes` returns the combined UTBMS list for a matter.",
    ),
    "get_time_entry_lookups": (
        _LOOKUPS,
        "`get_time_entry` shows the fields an existing time entry carries.",
    ),
    "get_time_grid_lookups": (
        _LOOKUPS,
        "`list_time_entries` returns the entries a time grid would show.",
    ),
    "get_transaction_lookups": (
        _LOOKUPS,
        "`get_transaction` shows the fields an existing transaction carries.",
    ),
    "list_ap_bills": (_PAYABLE, _WEB_PAYABLE),
    "list_ap_payments": (_PAYABLE, _WEB_PAYABLE),
    "list_ap_vendors": (_PAYABLE, _WEB_PAYABLE),
    "list_banks": (
        _BANKING,
        "Copy the bank ID from the Rocket Matter web app; `list_transactions` "
        "accepts it.",
    ),
    "list_billable_items": (
        _BILLING,
        "`list_time_entries` filters by matter; `list_expenses` is filtered "
        "locally.",
    ),
    "list_chart_of_accounts": (
        _BANKING,
        "Review the chart of accounts in the Rocket Matter web app.",
    ),
    "list_timekeepers": (
        _SUMMARY,
        "`list_users` returns the firm's people; total `list_time_entries` "
        "locally for hours.",
    ),
    "update_ap_bill": (_PAYABLE, _WEB_PAYABLE),
    "update_ap_vendor": (_PAYABLE, _WEB_PAYABLE),
}
