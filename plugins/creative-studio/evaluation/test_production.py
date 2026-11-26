import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageDraw

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/creative-director/scripts"
sys.path.insert(0, str(SCRIPTS))
from job_assets import audit, confined, sha256
from studio_image import edit, lift_shadows, preflight, restore, verify


class ProductionTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = Image.new("RGBA", (10, 10), (20, 10, 5, 255))
        self.mask = self.root / "mask.png"
        region = Image.new("L", self.source.size)
        region.putpixel((4, 4), 255)
        region.save(self.mask)
        self.spec = {"trim_inches": [2, 2], "bleed_inches": [0.25] * 4,
                     "safe_inches": [0.1] * 4, "ppi": 20, "format": "PNG",
                     "icc_sha256": None, "alpha": "forbidden", "crop": [0, 0, 10, 10]}

    def invoke(self, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / "studio_image.py"), *map(str, args)],
                              capture_output=True, text=True)

    def test_masked_edit_preserves_outside(self):
        candidate = Image.new("RGBA", self.source.size, "red")
        edited = edit(self.source, candidate, self.mask)
        self.assertEqual(edited.getpixel((4, 4)), (255, 0, 0, 255))
        outside = self.root / "outside.png"
        region = Image.new("L", self.source.size, 255)
        region.putpixel((4, 4), 0)
        region.save(outside)
        self.assertEqual(verify(self.source, edited, outside)["status"], "PASS")
        self.assertEqual(verify(self.source, edited, self.mask, outside=True)["protected_pixels"], 99)
        self.assertEqual(verify(self.source, edited, self.mask)["changed_protected_pixels"], 1)

    def test_alpha_change_detected(self):
        candidate = self.source.copy()
        candidate.putpixel((4, 4), (20, 10, 5, 0))
        self.assertEqual(verify(self.source, candidate, self.mask)["status"], "FAIL")

    def test_alignment_and_invalid_mask(self):
        with self.assertRaises(ValueError):
            verify(self.source, Image.new("RGB", (12, 10)), self.mask)
        Image.new("L", self.source.size, 127).save(self.mask)
        with self.assertRaises(ValueError):
            edit(self.source, self.source, self.mask)

    def test_restoration_changes_only_damage_and_preserves_alpha(self):
        self.source.putpixel((4, 4), (240, 240, 240, 71))
        output = restore(self.source, self.mask)
        self.assertEqual(output.getpixel((4, 4)), (20, 10, 5, 71))
        self.assertEqual(output.getpixel((5, 4)), self.source.getpixel((5, 4)))
        Image.new("L", self.source.size, 255).save(self.mask)
        with self.assertRaises(ValueError):
            restore(self.source, self.mask)

    def test_shadow_lift_preserves_alpha_highlights_and_protected_pixels(self):
        source = Image.new("RGBA", (32, 32), (20, 20, 20, 91))
        source.putpixel((16, 16), (180, 180, 180, 91))
        mask = Image.new("L", source.size)
        ImageDraw.Draw(mask).rectangle((8, 8, 23, 23), fill=255)
        mask.save(self.mask)
        result = lift_shadows(source, self.mask, 12, 4)
        self.assertEqual(verify(source, result, self.mask, outside=True)["status"], "PASS")
        self.assertEqual(result.getpixel((16, 16)), (180, 180, 180, 91))
        self.assertGreater(result.getpixel((15, 16))[0], 20)
        self.assertEqual(result.getpixel((15, 16))[3], 91)
        self.assertEqual(result.getpixel((8, 8)), source.getpixel((8, 8)))
        with self.assertRaises(ValueError):
            lift_shadows(source, self.mask, 12, 32)

    def test_proof_resolution_and_original(self):
        source, spec, proof = (self.root / filename for filename in ["src.png", "spec.json", "proof.png"])
        self.source.save(source)
        checksum = sha256(source)
        spec.write_text(json.dumps(self.spec))
        result = self.invoke("proof", source, spec, proof)
        self.assertEqual(result.returncode, 0, result.stderr)
        with Image.open(proof) as image:
            self.assertEqual(image.size, (50, 50))
        self.assertEqual(json.loads(result.stdout)["source_effective_ppi"], 4)
        self.assertEqual(json.loads(result.stdout)["status"], "PROOF")
        self.assertEqual(self.invoke("proof", source, spec, proof).returncode, 2)
        self.assertEqual(sha256(source), checksum)

    def test_transparency_outside_crop_and_conflicting_jpeg(self):
        self.source.putpixel((0, 0), (0, 0, 0, 0))
        self.spec.update(crop=[1, 1, 10, 10])
        self.assertEqual(preflight(self.source, self.spec)["checks"]["alpha"], "PASS")
        self.spec.update(crop=[0, 0, 10, 10], alpha="required", format="JPEG")
        self.assertEqual(preflight(self.source, self.spec)["checks"]["format_alpha"], "FAIL")

    def test_icc_and_incompatible_crop(self):
        self.spec["icc_sha256"] = "a" * 64
        self.assertEqual(preflight(self.source, self.spec)["checks"]["icc"], "FAIL")
        self.spec["crop"] = [0, 0, 10, 5]
        with self.assertRaises(ValueError):
            preflight(self.source, self.spec)

    def test_path_isolation(self):
        job = self.root / "client-a/job-1"
        job.mkdir(parents=True)
        self.source.save(job / "src.png")
        self.source.save(job / "candidate.png")
        (job / "alias.png").symlink_to(job / "src.png")
        with self.assertRaises(ValueError):
            confined(job, "alias.png")
        with self.assertRaises(ValueError):
            confined(job, "../src.png")
        prefix = ("--job", self.root, "client-a", "job-1")
        self.assertEqual(self.invoke(*prefix, "verify", "alias.png", "candidate.png", "mask.png").returncode, 2)
        self.assertEqual(self.invoke(*prefix, "restore", "src.png", "mask.png", "/bad.png").returncode, 2)

    def test_rights_scopes_and_tampering(self):
        asset = self.root / "master.png"
        self.source.save(asset)
        license_file = self.root / "license.txt"
        license_file.write_text("Synthetic local test authorization")
        row = {"id": "master", "path": asset.name, "sha256": sha256(asset),
               "source": "Synthetic fixture", "tool": "Pillow", "human_contributions": "Fixture design",
               "rights": "approved", "approved_uses": ["print"], "expires": "2099-01-01",
               "evidence": license_file.name, "evidence_sha256": sha256(license_file)}
        (self.root / "assets.json").write_text(json.dumps({"client": "client-a", "job": "job-1", "assets": [row]}))
        self.assertEqual(audit(self.root, "client-a", "job-1", "print")["status"], "DOCUMENTED")
        self.assertEqual(audit(self.root, "client-a", "job-1", "web")["status"], "REVIEW")
        license_file.write_text("Changed")
        self.assertEqual(audit(self.root, "client-a", "job-1", "print")["status"], "REVIEW")
        with self.assertRaises(ValueError):
            audit(self.root, "client-b", "job-1", "print")
