# Versioned brand record protocol (v0.9.7)
1. Use a stable `brand_id` distinct from display name and a monotonic `version`. Each change creates a new record with `supersedes`, UTC timestamp, source, and approver.
2. Fields may be `approved`, `provisional`, `unknown`, or `rejected`. Only approved facts may be represented as approved.
3. Approved assets require actual source bytes, SHA-256 digest, file type, canonical dimensions if known, and an approval record. A URL or generated approximation is not proof of approved identity.
4. Verify logo byte identity where exact reuse is required; visually inspect the final output for distortion, cropping, readability and correct brand. Image generation cannot guarantee pixel-identical logo reproduction.
5. Never carry facts or assets across brands. Use one `brand_id` per request, with explicit switching.
6. No persistent storage is implied by this protocol. Export/import JSON or connect an authorized database before claiming cross-session retrieval. Never overwrite a live client profile without approval.
