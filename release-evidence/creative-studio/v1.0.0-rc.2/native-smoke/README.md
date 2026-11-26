# Standalone native image smoke test

The native ChatGPT image tool generated one 1536×1024 golden mountain-lake artwork on November 26, 2026. The prompt requested a log cabin, fisherman and fishing line, eagle with visible fish, water reflections, and oil-on-linen treatment. Review identified the requested subjects and coherent atmosphere and reflections. The rendition leans photographic in the focal subjects, so the traditional oil treatment merits human review. This standalone image was never run through the installed candidate and has no benchmark score.

The native editor then received the source with a request for a small shadow lift in the fisherman's coat and dock. A hand-drawn binary mask defined the scope for numeric comparison.

| Attempt | Evidence | Finding |
| --- | --- | --- |
| Native enhancement | [Image](native-enhancement.png) and [pixel check](native-protected-check.json) | 1,463,540 of 1,466,949 protected pixels changed. Failed protected-pixel requirement. |
| Correction 1, masked native composite | [Image](protected-composite.png) and [pixel check](composite-protected-check.json) | Zero protected pixels changed. The hard boundary is visible in the dock crop. Held on visual review. |
| Correction 2, local shadow lift | [Image](local-shadow-lift.png), [pixel check](shadow-lift-protected-check.json) and [tone comparison](local-tone-comparison.json) | Zero protected pixels changed. The 100% dock crop showed a smoother transition. Mean luma for the originally dark pixels in the allowed region rose from 35.30 to 42.60. |

The [untouched source](landscape.png) and [allowed mask](enhancement-allowed.png) are retained. The corrected output used `lift-shadows --lift 15 --feather 12` on the source. The inspectable evidence supports local correction of this specific defect. Broader native art and edit reliability remains open.
