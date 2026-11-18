# Row normalization contract

The optional script accepts `python3 scripts/normalize_records.py PATH --mapping MAPPING_JSON_PATH` relative to the skill directory. CSV needs Python standard library; XLSX additionally needs openpyxl. JSON mapping describes one flat table, not an arbitrary accounting file. No PDF/OCR support is claimed; use host PDF tools and visual confirmation separately. Output is JSON on stdout; errors are JSON on stderr with exit 2. Nothing is uploaded and the source is never modified.

Example mapping (canonical field → exact source header):
```json
{
  "client_id":"sample-retail",
  "currency":"USD",
  "period_start":"2026-01-01",
  "period_end":"2026-01-31",
  "accounting_basis":"owner-confirmed accrual",
  "sheet":"Sales",
  "header_row":1,
  "fields":{"date":"Date","revenue":"Net Sales","cost":"Direct Cost"},
  "numeric_fields":["revenue","cost"],
  "date_fields":["date"],
  "required_fields":["date","revenue"],
  "control_totals":{"revenue":"1000.00"},
  "tolerance":"0.01"
}
```
`sheet` applies to XLSX and must explicitly name the sheet; never default to an unseen worksheet. `header_row` is 1-indexed. Dates must be unambiguous ISO YYYY-MM-DD or actual Excel date/datetime cells. Currency is metadata; currency conversion is never inferred. Numeric fields accept finite decimal strings, thousands commas with groups of three, and parenthesized negatives; they reject currency symbols, percentages, booleans and malformed separators. Require an explicit confirmed field/sign mapping for refunds and costs. Rates and currencies are never guessed. Required missing values, invalid fields, formulas without verified values, duplicates, out-of-period dates and total mismatches are surfaced as review issues. Repeated exact mapped rows are flagged but retained; review them before aggregating.

XLSX formulas are reported as unresolved formula cells rather than trusting stale cached results. Export a reviewed values-only copy or verify/recalculate through host tools. The script does not execute Excel formulas. Merged cells, multirow reports and subtotals need a reviewed extraction into one flat table first. Duplicate mapped headers are rejected. Totals cover mapped numeric values, retaining flags for incomplete data; they must not be treated as approved financial inputs while issues remain.

Output includes client/context, source SHA256, filename, worksheet, row and field-cell provenance, normalized values, per-row issues, totals, control differences and `review_status`. `ready_for_review` means technical checks found no issues; the advisor still must confirm accounting meaning, cost completeness and decision fit. Missing fields remain null. Source hashes and names identify evidence, not permission to merge clients.



