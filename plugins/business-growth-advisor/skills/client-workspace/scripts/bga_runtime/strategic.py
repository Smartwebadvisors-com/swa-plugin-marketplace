"""Portable Strategic Business Planning reports shared by the skill and API."""
import json
import re
from datetime import date
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

CANVAS = {
    "customer_segments": "Customer segments", "value_propositions": "Value propositions",
    "channels": "Channels", "customer_relationships": "Customer relationships",
    "revenue_streams": "Revenue streams", "key_resources": "Key resources",
    "key_activities": "Key activities", "key_partners": "Key partners",
    "cost_structure": "Cost structure",
}
PROFILE = {"jobs": "Customer jobs", "pains": "Pains", "gains": "Gains"}
VALUE_MAP = {"products_services": "Products and services", "pain_relievers": "Pain relievers",
             "gain_creators": "Gain creators"}
MARKETING = {"positioning": "Positioning", "offers": "Offers", "objectives": "Strategic objectives",
             "priorities": "Marketing priorities", "constraints": "Constraints", "metrics": "Performance metrics"}
KINDS = ("combined", "business_model_canvas", "value_proposition_canvas", "customer_profile",
         "value_map", "customer_scoring", "validation_plan", "recommendations", "marketing")
TITLES = {
    "combined": "Strategic business plan", "business_model_canvas": "Business Model Canvas",
    "value_proposition_canvas": "Value Proposition Canvas", "customer_profile": "Customer Profile",
    "value_map": "Value Map", "customer_scoring": "Customer pain and qualification scoring",
    "validation_plan": "Customer validation plan", "recommendations": "Strategic recommendations",
    "marketing": "Marketing implementation brief",
}
PAIN_FACTORS = ("severity", "frequency", "urgency")
QUALIFICATION_FACTORS = ("fit", "need", "ability_to_buy", "decision_access")
EVIDENCE = {"verified": "Verified fact", "customer_reported": "Customer-reported",
            "hypothesis": "Hypothesis", "unknown": "Unknown"}
UNKNOWN = "Unknown / awaiting evidence"
MAX_REPORT_BYTES = 256 * 1024

SCHEMA = json.loads(Path(__file__).with_name("strategic-report.schema.json").read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())


def sections(report):
    """Yield groups containing assertions, including segment-level assertions."""
    yield "business_model", report.get("business_model", {})
    yield "marketing", report.get("marketing", {})
    yield "plan", {key: report.get(key, []) for key in ("validation", "recommendations")}
    for segment in report.get("segments", []):
        yield segment["id"], {"segment": [segment["customer"]], "proposition": [segment["proposition"]]}
        yield segment["id"], segment.get("profile", {})
        yield segment["id"], segment.get("value_map", {})
        yield segment["id"], {"qualification": segment.get("qualification", [])}


def validate(report, client_id=None):
    encoded = json.dumps(report, ensure_ascii=False, allow_nan=False).encode("utf-8")
    if contains_null(report):
        raise ValueError("Strategic report contains a null character")
    if len(encoded) > MAX_REPORT_BYTES:
        raise ValueError("Strategic report exceeds 256 KiB")
    error = next(VALIDATOR.iter_errors(report), None)
    if error:
        location = ".".join(map(str, error.absolute_path)) or "report"
        raise ValueError(f"Invalid strategic report at {location} ({error.validator})")
    if client_id is not None and report["client_id"] != client_id:
        raise ValueError("Strategic report client does not match the selected client")
    unique_ids(report.get("segments", []), "segment")
    evidence_ids = unique_ids(report.get("evidence", []), "evidence")
    for _, groups in sections(report):
        for items in groups.values():
            for claim in items:
                if not set(claim["evidence_refs"]) <= evidence_ids:
                    raise ValueError("Strategic report contains an unresolved evidence reference")
                if claim.get("due_date") and claim.get("review_date"):
                    if date.fromisoformat(claim["review_date"]) < date.fromisoformat(claim["due_date"]):
                        raise ValueError("Review date cannot precede the due date")
    return report


def contains_null(value):
    if isinstance(value, str):
        return "\x00" in value
    if isinstance(value, dict):
        return any(contains_null(key) or contains_null(item) for key, item in value.items())
    if isinstance(value, list):
        return any(contains_null(item) for item in value)
    return False


def unique_ids(items, kind):
    ids = {item["id"] for item in items}
    if len(ids) != len(items):
        raise ValueError(f"Strategic report contains duplicate {kind} IDs")
    return ids


def score(factors, expected):
    """Mean of equally weighted 0–4 factors, expressed as a percentage."""
    if any(factors.get(key) is None for key in expected):
        return None
    return round(sum(factors[key] for key in expected) * 25 / len(expected), 1)


def scores(report):
    validate(report)
    return [{
        "segment_id": segment["id"],
        "pain": score_rows(segment.get("profile", {}).get("pains", []), PAIN_FACTORS),
        "qualification": score_rows(segment.get("qualification", []), QUALIFICATION_FACTORS),
    } for segment in report.get("segments", [])]


def score_rows(items, factors):
    return [{"text": item["text"], "inputs": {key: item.get("factors", {}).get(key) for key in factors},
             "score": score(item.get("factors", {}), factors), "evidence_refs": item["evidence_refs"]}
            for item in items]


def evidence_label(claim, evidence):
    references = claim["evidence_refs"]
    return ", ".join(f"{ref} ({EVIDENCE[evidence[ref]['classification']]})" for ref in references) or "Unknown / no supporting evidence supplied"


def action_text(item):
    details = (("Owner", "owner"), ("Due date", "due_date"), ("Metric", "metric"),
               ("Review date", "review_date"), ("Success criterion", "success_criterion"),
               ("Stop condition", "stop_condition"), ("Alternative", "alternative"))
    return " | ".join(f"{label} — {item.get(key) or UNKNOWN}" for label, key in details
                      if key in item or key in {"owner", "due_date", "metric", "review_date"})


def report_sections(report, kind):
    """Build a structured edition used for both Markdown and PDF."""
    if kind not in KINDS:
        raise ValueError("Unknown strategic report kind")
    evidence = {item["id"]: item for item in report.get("evidence", [])}
    output = [("Decision context", [report.get("decision") or UNKNOWN])]
    refs = set()

    def group(title, items, factors=(), action=False, metric=False):
        lines = []
        for item in items:
            refs.update(item["evidence_refs"])
            text = f"{item['text']} [{evidence_label(item, evidence)}]"
            if factors:
                values = item.get("factors", {})
                result = score(values, factors)
                rating = f"{result:g}/100" if result is not None else UNKNOWN
                inputs = ", ".join(f"{key.replace('_', ' ')} {values.get(key) if values.get(key) is not None else '?'}"
                                   for key in factors)
                text += f" | Score {rating} ({inputs})"
            if action:
                text += f" | {action_text(item)}"
            if metric:
                fields = ("definition", "unit", "period", "baseline", "target", "data_source")
                text += " | " + " | ".join(
                    f"{key.replace('_', ' ').capitalize()} — {item[key] if item.get(key) is not None else UNKNOWN}"
                    for key in fields
                )
            lines.append(text)
        output.append((title, lines or [UNKNOWN]))

    if kind in ("combined", "business_model_canvas"):
        for key, title in CANVAS.items():
            group(f"Business Model Canvas / {title}", report.get("business_model", {}).get(key, []))

    if kind in ("combined", "value_proposition_canvas", "customer_profile", "value_map", "customer_scoring"):
        if not report.get("segments"):
            output.append(("Customer segments", [UNKNOWN]))
        for segment in report.get("segments", []):
            group(f"Segment {segment['id']}", [segment["customer"]])
            if kind in ("combined", "value_proposition_canvas", "value_map"):
                group("Value proposition", [segment["proposition"]])
            if kind in ("combined", "value_proposition_canvas", "customer_profile"):
                for key, title in PROFILE.items():
                    group(title, segment.get("profile", {}).get(key, []), PAIN_FACTORS if key == "pains" else ())
            elif kind == "customer_scoring":
                group("Pains", segment.get("profile", {}).get("pains", []), PAIN_FACTORS)
            if kind in ("combined", "value_proposition_canvas", "value_map"):
                for key, title in VALUE_MAP.items():
                    group(title, segment.get("value_map", {}).get(key, []))
            if kind in ("combined", "customer_scoring"):
                group("Customer qualification", segment.get("qualification", []), QUALIFICATION_FACTORS)
        if kind in ("combined", "customer_scoring", "customer_profile", "value_proposition_canvas"):
            output.append(("Scoring method", ["Advisory rubric. Equal weights, 0–4 per factor. Missing inputs leave the score unknown. A score is a judgment, not measured demand."]))

    if kind in ("combined", "validation_plan"):
        group("Customer validation plan", report.get("validation", []), action=True)
    if kind in ("combined", "recommendations"):
        group("Strategic recommendations", report.get("recommendations", []), action=True)
    if kind in ("combined", "marketing"):
        for key, title in MARKETING.items():
            group(title, report.get("marketing", {}).get(key, []), metric=key == "metrics")

    citations = []
    for ref, item in evidence.items():
        if kind != "combined" and ref not in refs:
            continue
        source = item.get("source") or {}
        citation = " | ".join(source[key] for key in ("name", "locator", "observed_on") if source.get(key))
        limitation = item.get("limitation")
        citations.append(f"{ref} · {EVIDENCE[item['classification']]} — {item['statement']}"
                         + (f" | {citation}" if citation else "")
                         + (f" | Limit: {limitation}" if limitation else ""))
    output.append(("Evidence and citations", citations or [UNKNOWN]))
    return output


def leadership(report, kind, groups):
    """Include decision, actions and material uncertainty in a compact summary."""
    evidence = report.get("evidence", [])
    counts = ", ".join(f"{label} {sum(item['classification'] == key for item in evidence)}"
                       for key, label in EVIDENCE.items())
    summary = [groups[0]]
    material = [(title, lines) for title, lines in groups[1:-1] if lines != [UNKNOWN]]
    priority_keys = {"Strategic recommendations": "recommendations", "Customer validation plan": "validation"}
    highlights = [(title, lines[:1]) for title, lines in material if title not in priority_keys and title != "Scoring method"]
    summary.extend(highlights[:1 if kind == "combined" else 3])

    for title, key in priority_keys.items():
        if not any(heading == title for heading, _ in material):
            continue
        first = report[key][0]
        lookup = {item["id"]: item for item in evidence}
        classifications = dict.fromkeys(EVIDENCE[lookup[ref]["classification"]] for ref in first["evidence_refs"])
        label = ", ".join(classifications) or "Unknown"
        details = " · ".join(
            f"{title} {first.get(key) or 'unknown'}"
            for title, key in (("Owner", "owner"), ("Due", "due_date"), ("Metric", "metric"), ("Review", "review_date"))
        )
        summary.append((title, [f"{first['text']} [{label}]", details]))

    if len(summary) == 1:
        summary.append(("Planning findings", [UNKNOWN]))
    citations = groups[-1][1]
    uncertain = [line for line in citations if " · Hypothesis — " in line or " · Unknown — " in line]
    other = [line for line in citations if line not in uncertain and line != UNKNOWN]
    if kind == "combined" and uncertain and other:
        citations = [uncertain[0], other[0]]
    else:
        citations = (uncertain + other)[:2]
    summary.append(("Evidence and uncertainty", [counts, *citations]))
    return summary


def edition(report, kind, mode):
    validate(report)
    groups = report_sections(report, kind)
    if mode == "leadership":
        return leadership(report, kind, groups)
    if mode != "consultant":
        raise ValueError("Unknown strategic report edition")
    return groups


def markdown(report, kind="combined", mode="consultant"):
    groups = edition(report, kind, mode)
    parts = [f"# {TITLES[kind]}", f"{plain_markdown(report['business_name'])} · {mode.capitalize()} edition"]
    if mode == "leadership":
        parts.append("See the consultant edition for all entries and source detail.")
    for title, lines in groups:
        parts.append(f"## {title}\n\n" + "\n".join(f"- {plain_markdown(line)}" for line in lines))
    return "\n\n".join(parts) + "\n"


def plain_markdown(text):
    return re.sub(r"([\\`*_{}\[\]()<>#!~|&])", r"\\\1", " ".join(text.split()))


def handoff(report, plan_id, version):
    """Build a manually supplied brief from a version approved by the API."""
    validate(report)
    if not report.get("segments") or not report.get("marketing", {}).get("priorities"):
        raise ValueError("The approved plan needs a segment and a marketing priority")
    segments = [{"id": s["id"], "customer": s["customer"], "value_proposition": s["proposition"]}
                for s in report["segments"]]
    marketing = {key: report["marketing"].get(key, []) for key in MARKETING}
    claims = [claim for segment in segments for claim in (segment["customer"], segment["value_proposition"])]
    claims.extend(claim for group in marketing.values() for claim in group)
    refs = {ref for claim in claims for ref in claim["evidence_refs"]}
    return {
        "schema_version": 1,
        "type": "business-growth-advisor.marketing-powerhouse-brief",
        "client_id": report["client_id"],
        "business_name": report["business_name"],
        "approved_plan": {"plan_id": plan_id, "version": version},
        "segments": segments,
        **marketing,
        "evidence": [item for item in report.get("evidence", []) if item["id"] in refs],
        "delivery": "manual_review_and_import",
    }
