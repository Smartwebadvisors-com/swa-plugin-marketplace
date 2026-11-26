"""Prepare the 42 pending host runs without recording provisional results."""
import argparse
import json
from pathlib import Path
import shutil
import sys

EVIDENCE = Path(__file__).resolve().parent
REPOSITORY = EVIDENCE.parents[2]
sys.path.insert(0, str(REPOSITORY / "plugins/creative-studio/evaluation"))

from acceptance_manager import AXES, manifest, record_result, report, sha256


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def prepare(root):
    index = json.loads((EVIDENCE / "acceptance-ledger.json").read_text())
    fixture_source = EVIDENCE / "benchmark-fixtures/inputs"
    fixtures = json.loads((fixture_source / "fixture-index.json").read_text())
    digest, specs = manifest()
    if index["fixture_sha256"] != digest:
        raise ValueError("Prior print evidence uses a different scenario manifest")

    root.mkdir(parents=True, exist_ok=False)
    shutil.copytree(fixture_source, root / "fixtures")
    for name, checksum in fixtures["asset_sha256"].items():
        if sha256(root / "fixtures" / name) != checksum:
            raise ValueError(f"Fixture changed: {name}")
    for row in index["runs"]:
        if row["scenario"] == "print":
            for attempt in row["attempts"]:
                if attempt["environment"] != "OFFLINE" or attempt["status"] != "PASS":
                    raise ValueError("Unexpected prior print result")
                for artifact in attempt["artifacts"]:
                    shutil.copyfile(EVIDENCE / artifact["path"], root / artifact["path"])
                record_result(root, {key: value for key, value in attempt.items()
                                      if key not in {"status", "totals"}})

    queue = []
    for spec in specs:
        scenario, run = spec["scenario"], spec["run"]
        if scenario == "print":
            continue
        inputs = {
            label: {"path": f"fixtures/{asset['path']}", "sha256": asset["sha256"]}
            for label, asset in fixtures["scenario_inputs"].get(scenario, {}).items()
        }
        if {label: item["sha256"] for label, item in inputs.items()} != spec["input_sha256"]:
            raise ValueError(f"Fixture map does not match the benchmark for {scenario}")

        slot = root / "runs" / scenario / f"run-{run}"
        slot.mkdir(parents=True)
        (slot / "prompt.txt").write_text(spec["prompt"] + "\n", encoding="utf-8")
        template = {
            "scenario": scenario, "run": run, "attempt": 0, "execution": "", "reviewer": "",
            "tool": "", "version": "", "environment": "HOST", "date": "", "prompt": spec["prompt"],
            "notes": "", "inputs": inputs, "artifacts": [],
            "checks": {name: {"status": "NOT VERIFIED", "evidence": ""} for name in spec["checks"]},
            "blocking_defects": [], "scores": {axis: None for axis in AXES},
        }
        write_json(slot / "submission-template.json", template)
        queue.append({"scenario": scenario, "run": run, "mode": spec["mode"],
                      "prompt_file": (slot / "prompt.txt").relative_to(root).as_posix(),
                      "submission_template": (slot / "submission-template.json").relative_to(root).as_posix(),
                      "inputs": inputs, "criteria": spec["criteria"], "checks": spec["checks"]})

    snapshot = report(root)
    if len(queue) != 42 or snapshot["final"] != {"PASS": 3, "FAIL": 0, "REVIEW": 0, "NOT RUN": 42}:
        raise ValueError("Unexpected queue or baseline acceptance totals")
    write_json(root / "run-queue.json", queue)
    write_json(root / "acceptance-baseline.json", snapshot)
    score_limits = {axis: {criterion: {"points": None, "evidence": "", "maximum": limit}
                           for criterion, limit in rules.items()} for axis, rules in AXES.items()}
    write_json(root / "scoring-guide.json", score_limits)
    shutil.copyfile(EVIDENCE / "HOST-ACCEPTANCE.md", root / "README.md")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_evidence_root", type=Path)
    prepare(parser.parse_args().new_evidence_root)
