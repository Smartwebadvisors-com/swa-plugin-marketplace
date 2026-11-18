# PDF and document delivery quality gate

The canonical report generator outputs Markdown. A PDF is a separate rendering step using supported host tools. A successful Markdown generation or GitHub test does **not** prove PDF quality.

Before delivering any rendered PDF:
1. Render every page to an image and visually inspect at normal reading size.
2. Ensure navy/dark header backgrounds have **white or high-contrast light text**; never dark text on dark navy. Check that every table header label is present.
3. Verify tables do not overflow, clip labels or split important row labels from values; repeat table headers on page breaks.
4. Avoid an almost-empty last page. Reflow sections, move a whole table or use a deliberate summary; never shrink text to unreadability.
5. Confirm totals, units, periods, caveats and unknown values match the canonical Markdown/record. Financial results must not silently change.
6. Confirm document identity and version, client confidentiality, footer/page numbers, accessible text selection and no placeholder or fabricated source.
7. Re-render after corrections and review again. Record visual QA as a separate status from calculator and conversational tests.

Observed regression examples: dark text on navy tables in plumbing and restaurant PDFs; missing/unreadable food-truck header labels; marketing agency report with an underused second page. These were **submitted artifact observations**, not proof of a specific PDF engine bug.
