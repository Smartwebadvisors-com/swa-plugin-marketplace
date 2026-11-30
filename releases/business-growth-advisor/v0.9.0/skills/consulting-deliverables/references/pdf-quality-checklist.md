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

## Pagination acceptance — multi-priority plans

- Keep each priority's heading, owner, due/review dates, metrics and stop condition in a **single unbroken section** when feasible. If it cannot fit, start that priority on the next page; never strand its heading or split its owner/stop condition across pages.
- In a ReportLab Platypus renderer, use a `KeepTogether` group per short priority, and `keepWithNext` on the heading. In DOCX, use paragraph `keep_with_next` and `keep_together` for the corresponding paragraphs. For long priorities that exceed one page, allow controlled splits at subsection boundaries.
- Check both A4 and US Letter only if those page sizes are actually supported; do not claim both are verified otherwise. For the synthetic landscaping example, explicitly check that **P2 does not start at the bottom of page 1 and continue on page 2**.
- Avoid forcing every priority to a new page when it creates mostly blank pages. Prefer moving a complete priority to the next page and adjusting preceding spacing, margins within readable bounds, or section ordering. Do not change the underlying plan facts to improve layout.
- Record page count, renderer/tool, visual reviewer and PASS/FAIL separately from source-code CI. These instructions alone do not modify an external PDF engine.
