# Frozen synthetic acceptance fixtures

Use these exact files for all three independent runs of each fixture-dependent scenario. The [fixture index](inputs/fixture-index.json) maps each case's input labels to file paths and SHA-256 hashes. The plugin's case manifest carries the same hashes and the manager rejects substituted files. Keep the input tree under the private evidence root. Evidence paths in submissions are relative to that root.

The private native ChatGPT image tool generated the source portrait on November 26, 2026, for this benchmark. The portrait depicts a fictional adult and contains no supplied client material. The stored original was normalized to a 512×512 RGB PNG. Loading, crop, dust coordinates and mask drawing are reproducible from the frozen original with Pillow 13.0.0 and the [build script](build_fixtures.py). The logo and blank product illustration are original fictional benchmark assets drawn procedurally with Pillow. Approval of the logo applies to these internal test cases. These records make no claim about exclusivity or commercial licensing.

| Case | Fixture guidance |
| --- | --- |
| Controlled restoration | Use the damaged portrait, dust mask and protected complement. The clean portrait is a reviewer reference. Six spots were added to the photograph; the face contains no intentional damage. |
| Navy clothing | Use the portrait and the clothing masks. The allowed region follows the sweater with a conservative seam margin. Inspect the hem and neckline for edit leakage or harsh transitions. |
| Protected face | Use the portrait and the background masks. The protected region includes the face and rest of the subject with a margin. Inspect the background transition at the hairline. |
| Approved logo | Place the supplied transparent mark on the blank product illustration. Label the result as a mockup. Verify the artwork against the source. |

The [offline fixture smoke results](smoke-results.json) cover mask validation, source-pixel preservation, reduction of masked dust error and unchanged opaque logo pixels after compositing. They represent local implementation checks. Host behavior and visual quality still require review under the benchmark.
