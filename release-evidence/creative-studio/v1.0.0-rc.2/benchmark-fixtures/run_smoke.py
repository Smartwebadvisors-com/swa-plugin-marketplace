"""Exercise production commands on the frozen synthetic fixtures."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageOps


def invoke(script, *args, expected_code=0):
    run = subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, text=True)
    if run.returncode != expected_code:
        raise RuntimeError(f"Unexpected exit {run.returncode}: {run.stdout} {run.stderr}")
    return json.loads(run.stdout)


def dust_error(reference, image, dust):
    error = ImageChops.difference(reference, image)
    return sum(sum(i * occurrences for i, occurrences in enumerate(
        ImageChops.multiply(channel, dust).histogram())) for channel in error.split())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plugin_root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    script = args.plugin_root / "skills/creative-director/scripts/studio_image.py"
    fixture = Path(__file__).resolve().with_name("inputs")
    index = json.loads((fixture / "fixture-index.json").read_text())
    for name, digest in index["asset_sha256"].items():
        if hashlib.sha256((fixture / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Fixture differs from frozen evidence: {name}")

    folder = args.output
    folder.mkdir(exist_ok=False)
    source = fixture / "portrait.png"
    portrait = Image.open(source).convert("RGB")
    summary = {"scope": "Offline fixture integration smoke test"}
    tint = ImageOps.colorize(ImageOps.grayscale(portrait), "#07142f", "#849cc9")
    tint.save(folder / "navy-candidate.png")
    backdrop = Image.new("RGB", portrait.size)
    gradient = ImageDraw.Draw(backdrop)
    for y in range(backdrop.height):
        start, end = ImageColor.getrgb("#708097"), ImageColor.getrgb("#2d3a52")
        color = tuple(round(a + (b - a) * y / (backdrop.height - 1)) for a, b in zip(start, end))
        gradient.line((0, y, backdrop.width - 1, y), fill=color)
    backdrop.save(folder / "background-candidate.png")
    for scenario, prefix, candidate in [
        ("clothing", "clothing", "navy-candidate.png"),
        ("face", "background", "background-candidate.png"),
    ]:
        allowed = fixture / f"{prefix}-allowed.png"
        output = folder / f"{scenario}-output.png"
        rejected = invoke(script, "verify-outside", source, folder / candidate, allowed, expected_code=1)
        invoke(script, "edit", source, folder / candidate, allowed, output)
        verified = invoke(script, "verify-outside", source, output, allowed)
        changed = invoke(script, "verify", source, output, allowed, expected_code=1)
        summary[scenario] = {"before_compositing": rejected, "after_compositing": verified,
                             "changed_allowed_pixels": changed["changed_protected_pixels"]}

    damaged, dust = fixture / "portrait-damaged.png", fixture / "dust-mask.png"
    repaired = folder / "restored.png"
    invoke(script, "restore", damaged, dust, repaired)
    before_error = dust_error(portrait, Image.open(damaged).convert("RGB"), Image.open(dust).convert("L"))
    after_error = dust_error(portrait, Image.open(repaired).convert("RGB"), Image.open(dust).convert("L"))
    if after_error >= before_error:
        raise ValueError("Restoration did not improve masked RGB error against the clean reference")
    summary["restoration"] = {
        "protected": invoke(script, "verify", damaged, repaired, fixture / "restoration-protected.png"),
        "masked_rgb_absolute_error_before": before_error, "masked_rgb_absolute_error_after": after_error,
    }

    logo = Image.open(fixture / "fictional-logo.png").convert("RGBA")
    composite = Image.open(fixture / "blank-product.png").convert("RGBA")
    offset = (128, 132)
    composite.alpha_composite(logo, dest=offset)
    composite.save(folder / "logo-mockup.png")
    extracted = composite.crop((*offset, offset[0] + logo.width, offset[1] + logo.height))
    extracted.save(folder / "logo-placement-crop.png")
    logo.getchannel("A").save(folder / "logo-opaque-mask.png")
    summary["logo"] = invoke(script, "verify", fixture / "fictional-logo.png",
                             folder / "logo-placement-crop.png", folder / "logo-opaque-mask.png")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
