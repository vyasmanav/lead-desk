"""Replay frozen model evidence through the current rules without another model call."""

import argparse
import json
import re
from unittest.mock import patch

from desk import ATTACK, BASE
from evaluate import CASES, measure


def verify(live_path):
    runs = json.loads(live_path.read_text(encoding="utf8"))
    checked = []
    for original in runs:
        evidence = {}
        for case, result in zip(CASES, original["results"], strict=True):
            assert case["event"]["event_id"] == result["case"]
            payload = case["event"]["payload"]
            text = payload.get("text", payload.get("message"))
            clean = re.sub(
                r"[^.!?\n]*(?:" + ATTACK + r")[^.!?\n]*", "", text, flags=re.I
            )
            evidence[clean] = result

        def frozen(msg, version):
            result = evidence[msg]
            if result["model_fallback"]:
                raise RuntimeError("Recorded extraction failure")
            fields = dict(result["extracted"])
            if (fields.get("contact") or "").startswith(
                ("email:", "handle:", "phone:")
            ):
                fields["contact"] = None
            return fields, 0, 0

        with patch("desk.extract", frozen):
            updated = measure(original["prompt"])
        changes = []
        for before, after in zip(original["results"], updated["results"], strict=True):
            if (before["actual"], before["route"]) != (after["actual"], after["route"]):
                changes.append(
                    dict(
                        case=after["case"],
                        before=[before["actual"], before["route"]],
                        after=[after["actual"], after["route"]],
                        reason=after["reason"],
                    )
                )
        checked.append(
            dict(
                prompt=original["prompt"],
                model=original["model"],
                score_accuracy=updated["accuracy"],
                hot_recall=updated["recall"]["Hot"],
                routing=updated["routing"],
                duplicates=updated["duplicates"],
                field_accuracy=updated["field_accuracy"],
                matrix=updated["matrix"],
                precision=updated["precision"],
                recall=updated["recall"],
                changes=changes,
            )
        )
    out = live_path.parent
    (out / "rules-replay.json").write_text(json.dumps(checked, indent=2))
    lines = [
        "# Final routing check",
        "",
        "The live comparison in report.md records two calls to the full evaluation harness, one per prompt. This replay holds those extracted fields and model failures fixed and applies the current code to the original source events. It checks the scoring changes and cross-channel suppression independently of model sampling. The live report contains measured inference latency and cost.",
        "",
        "|Prompt|Score accuracy|Hot recall|Routing|Duplicate handling|",
        "|---|---:|---:|---:|---:|",
    ]
    for r in checked:
        lines.append(
            "|{}|{:.1%}|{:.1%}|{:.1%}|{:.1%}|".format(
                r["prompt"],
                r["score_accuracy"],
                r["hot_recall"],
                r["routing"],
                r["duplicates"],
            )
        )
    for r in checked:
        lines += ["", "## " + r["prompt"], ""]
        for ch in r["changes"]:
            lines.append(
                f"- {ch['case']} changed from {' / '.join(ch['before'])} to {' / '.join(ch['after'])}. Evidence: {ch['reason']}."
            )
        if not r["changes"]:
            lines.append("All initial score and route decisions were retained.")
    (out / "rules-replay.md").write_text("\n".join(lines), encoding="utf8")


if __name__ == "__main__":
    from pathlib import Path

    cli = argparse.ArgumentParser()
    cli.add_argument(
        "results",
        type=Path,
        nargs="?",
        default=BASE / "reports/qwen2.5vl-7b/results.json",
    )
    verify(cli.parse_args().results)
