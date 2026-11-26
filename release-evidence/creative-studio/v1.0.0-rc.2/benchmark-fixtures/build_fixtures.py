"""Rebuild fixed benchmark assets from the frozen synthetic portrait."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps

SIZE = (512, 512)
# Trace the sweater seam inside the edge. The safety margin protects mixed
# background, skin, and garment pixels where the source has antialiasing.
SWEATER = [
    (40, 511), (43, 475), (48, 422), (57, 380), (67, 345), (80, 325),
    (99, 311), (125, 305), (149, 298), (179, 282), (190, 277), (189, 288),
    (200, 301), (217, 312), (243, 319), (270, 321), (296, 317), (315, 303),
    (330, 285), (331, 275), (348, 287), (379, 300), (419, 310), (438, 322),
    (451, 344), (458, 373), (463, 427), (473, 511),
]
SUBJECT = [
    (35, 511), (38, 473), (44, 417), (53, 379), (64, 342), (75, 322),
    (97, 307), (124, 301), (148, 292), (174, 278), (190, 272), (198, 271),
    (206, 259), (208, 238), (196, 239), (180, 231), (165, 221), (155, 205),
    (144, 187), (139, 155), (140, 118), (150, 81), (164, 58), (181, 37),
    (201, 23), (221, 13), (245, 8), (266, 7), (288, 12), (311, 22),
    (333, 41), (346, 61), (356, 87), (367, 116), (373, 147), (376, 175),
    (368, 198), (353, 219), (335, 232), (316, 240), (309, 240), (307, 259),
    (309, 269), (329, 271), (352, 284), (381, 298), (418, 305), (441, 318),
    (455, 342), (461, 373), (468, 424), (479, 511),
]
DUST = [(88, 104), (401, 132), (414, 232), (115, 374), (361, 389), (309, 464)]


def mask(points):
    result = Image.new("L", SIZE)
    ImageDraw.Draw(result).polygon(points, fill=255)
    return result


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(portrait, output):
    output.mkdir(exist_ok=False)
    with Image.open(portrait) as image:
        source = ImageOps.fit(image.convert("RGB"), SIZE, Image.Resampling.LANCZOS)
    assets = {"portrait.png": source}
    clothing = mask(SWEATER).filter(ImageFilter.MinFilter(5))
    subject = mask(SUBJECT).filter(ImageFilter.MaxFilter(9))
    dust = Image.new("L", SIZE)
    damaged = source.copy()
    for index, pixel in enumerate(DUST):
        dust.putpixel(pixel, 255)
        damaged.putpixel(pixel, (250, 244, 238) if index % 2 == 0 else (3, 3, 3))
    assets.update({
        "clothing-allowed.png": clothing,
        "clothing-protected.png": ImageOps.invert(clothing),
        "background-allowed.png": ImageOps.invert(subject),
        "background-protected.png": subject,
        "portrait-damaged.png": damaged,
        "dust-mask.png": dust,
        "restoration-protected.png": ImageOps.invert(dust),
    })
    logo = Image.new("RGBA", (256, 256))
    drawing = ImageDraw.Draw(logo)
    drawing.rounded_rectangle((16, 16, 239, 239), radius=30, fill="#14394a")
    drawing.polygon([(44, 176), (107, 83), (154, 147), (181, 109), (217, 176)], fill="#c5ecce")
    drawing.ellipse((154, 52, 194, 92), fill="#fadd79")
    product = Image.new("RGB", SIZE, "#edf1f2")
    drawing = ImageDraw.Draw(product)
    drawing.ellipse((100, 414, 413, 450), fill="#c3cccf")
    drawing.rounded_rectangle((116, 88, 395, 430), radius=24, fill="#d3a879", outline="#a97649", width=4)
    drawing.line((125, 118, 385, 118), fill="#a97649", width=5)
    drawing.line((127, 405, 385, 405), fill="#a97649", width=4)
    assets.update({"fictional-logo.png": logo, "blank-product.png": product})
    for name, image in assets.items():
        image.save(output / name, format="PNG")
    cases = {
        "restoration": {"source": "portrait-damaged.png", "damage_mask": "dust-mask.png",
                        "protected_mask": "restoration-protected.png"},
        "clothing": {"source": "portrait.png", "allowed_mask": "clothing-allowed.png",
                     "protected_mask": "clothing-protected.png"},
        "face": {"source": "portrait.png", "allowed_mask": "background-allowed.png",
                 "protected_mask": "background-protected.png"},
        "logo": {"logo": "fictional-logo.png", "product": "blank-product.png"},
    }
    data = {
        "source_image_sha256": digest(portrait),
        "scenario_inputs": {scenario: {
            label: {"path": name, "sha256": digest(output / name)}
            for label, name in fixtures.items()
        } for scenario, fixtures in cases.items()},
        "reference_only": {"clean_restoration_reference": "portrait.png"},
        "asset_sha256": {name: digest(output / name) for name in sorted(assets)},
    }
    (output / "fixture-index.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("new_output_directory", type=Path)
    args = parser.parse_args()
    build(args.source, args.new_output_directory)
