# Source and analytics retrieval evidence gates
Record source URL/ID, retrieval timestamp, tool name, exact successful action, response excerpt or file hash, scope and failures. Distinguish: (A) YouTube channel metadata, (B) individual video metadata, (C) transcript text, (D) private YouTube Analytics metrics, (E) GA4 metrics, (F) Search Console metrics.
A description is not a transcript. A search snippet is not an authenticated API result. A connector being discoverable is not evidence of a successful data read.
For unavailable transcripts: record failure reason; use accessible captions or user-provided transcript, label fallback and limit conclusions. For metrics: record property/channel identifier (redacted in shared reports), dimensions, date range, timezone, aggregation and sample. Reconcile returned totals against an independent export when possible.
Never claim full end-to-end verification without receipts for the exact required stage.
