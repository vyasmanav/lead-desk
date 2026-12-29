"""Run labelled scenarios in isolated SQLite databases. Outputs are evidence, not fixtures."""

import argparse
import json
import os
import statistics
import time
from pathlib import Path
from desk import BASE, MODE, FIELDS, db, process

CASES = json.loads((BASE / "fixtures/leads.json").read_text(encoding="utf8"))
CLASSES = ["Hot", "Warm", "Cold"]


def measure(version):
    c = db(":memory:")
    results = []
    for case in CASES:
        e = case["event"]
        t = time.perf_counter()
        lid = process(c, e, version)
        latency = time.perf_counter() - t
        lead = dict(c.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone())
        fields = json.loads(lead["fields"])
        exp = case["expected"]
        dup = None
        if case["group"] == "duplicate":
            before = c.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
            same = process(c, e, version) == lid
            replay = c.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == before
            src = e["source"]
            other = "instagram" if src == "website" else "website"
            alt = {
                "source": other,
                "event_id": e["event_id"] + "-cross",
                "payload": {
                    "email": e["payload"]["email"],
                    ("text" if other == "instagram" else "message"): e["payload"].get(
                        "text"
                    )
                    or e["payload"]["message"],
                },
            }
            dup = (
                same
                and replay
                and process(c, alt, version) == lid
                and c.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == before
            )
        print(
            f"{version} {e['event_id']} {lead['score']} {lead['status']} {latency:.1f}s",
            flush=True,
        )
        results.append(
            dict(
                case=e["event_id"],
                expected=exp["score"],
                actual=lead["score"],
                route=lead["status"],
                route_ok=lead["status"] == exp["status"],
                extracted=fields,
                expected_fields=exp["fields"],
                model_fallback=bool(
                    c.execute(
                        "SELECT 1 FROM errors WHERE stage='model' AND event=?",
                        (e["source"] + ":" + e["event_id"],),
                    ).fetchone()
                ),
                fields_ok={
                    k: (fields.get(k) or "").lower() == (exp["fields"][k] or "").lower()
                    for k in FIELDS
                },
                duplicate_ok=dup,
                seconds=latency,
                reason=lead["reason"],
            )
        )
    matrix = {k: {j: 0 for j in CLASSES} for k in CLASSES}
    for r in results:
        matrix[r["expected"]][r["actual"]] += 1
    n = len(results)
    field_hits = {k: sum(r["fields_ok"][k] for r in results) for k in FIELDS}
    usage = [
        json.loads(r[0])
        for r in c.execute("SELECT detail FROM history WHERE event='validated-output'")
    ]
    cost = 0 if MODE == "offline" else None
    if MODE != "offline" and all(
        os.getenv(k) for k in ("INPUT_USD_PER_M", "OUTPUT_USD_PER_M")
    ):
        cost = (
            sum(
                u["input_tokens"] * float(os.environ["INPUT_USD_PER_M"])
                + u["output_tokens"] * float(os.environ["OUTPUT_USD_PER_M"])
                for u in usage
            )
            / 1e6
            / n
        )
    dups = [r["duplicate_ok"] for r in results if r["duplicate_ok"] is not None]
    c.close()
    return dict(
        prompt=version,
        model=MODE,
        accuracy=sum(matrix[k][k] for k in CLASSES) / n,
        matrix=matrix,
        precision={
            k: matrix[k][k] / max(1, sum(matrix[j][k] for j in CLASSES))
            for k in CLASSES
        },
        recall={k: matrix[k][k] / max(1, sum(matrix[k].values())) for k in CLASSES},
        field_accuracy=sum(field_hits.values()) / (n * len(FIELDS)),
        field_hits=field_hits,
        routing=sum(r["route_ok"] for r in results) / n,
        duplicates=sum(dups) / len(dups),
        seconds_per_lead=statistics.mean(r["seconds"] for r in results),
        usd_per_lead=cost,
        results=results,
    )


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument(
        "--out",
        type=Path,
        default=BASE / "reports" / MODE.replace("/", "_").replace(":", "-"),
    )
    out = cli.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    runs = [measure(v) for v in ["v1", "v2"]]
    (out / "results.json").write_text(json.dumps(runs, indent=2))
    lines = [
        "# Evaluation",
        "",
        f"Model: {MODE}. 30 synthetic labelled cases. Each variant starts with an empty database. Latency covers first-event processing. Field accuracy includes nulls. Costs cover reported successful calls; failed requests may incur additional charges.",
        "",
        "|Prompt|Score accuracy|Hot recall|Field accuracy|Routing|Duplicates|Seconds/lead|USD/lead|",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in runs:
        lines.append(
            "|{}|{:.1%}|{:.1%}|{:.1%}|{:.1%}|{:.1%}|{:.4f}|{}|".format(
                r["prompt"],
                r["accuracy"],
                r["recall"]["Hot"],
                r["field_accuracy"],
                r["routing"],
                r["duplicates"],
                r["seconds_per_lead"],
                r["usd_per_lead"],
            )
        )
    for r in runs:
        lines += [
            "",
            "## " + r["prompt"],
            "",
            "|Expected / predicted|Hot|Warm|Cold|Precision|Recall|",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for k in CLASSES:
            lines += [
                "|"
                + k
                + "|"
                + "|".join(str(r["matrix"][k][j]) for j in CLASSES)
                + f"|{r['precision'][k]:.1%}|{r['recall'][k]:.1%}|"
            ]
        errors = [
            x
            for x in r["results"]
            if x["actual"] != x["expected"]
            or not x["route_ok"]
            or not all(x["fields_ok"].values())
        ]
        lines += ["", "### Failure analysis", ""] + [
            f"- {x['case']}: expected {x['expected']}, predicted {x['actual']}; route {x['route']}; evidence {x['reason']}; mismatched fields: {', '.join(k for k, v in x['fields_ok'].items() if not v) or 'none'}."
            for x in errors
        ]
        if not errors:
            lines.append(
                "No mismatches in these fixtures. Their small size and shared service vocabulary limit generalization."
            )
    lines += [
        "",
        "## Choice and limitations",
        "",
        "The offline control bypasses prompts, so identical runs cannot rank them. Run both with a configured model before claiming a prompt improvement."
        if MODE == "offline"
        else "Prefer the variant with the highest Hot recall, then routing accuracy, then extraction accuracy and lower cost. Selected: "
        + max(
            runs,
            key=lambda r: (
                r["recall"]["Hot"],
                r["routing"],
                r["field_accuracy"],
                -(r["usd_per_lead"] or 0),
            ),
        )["prompt"],
        "",
        "V2 adds explicit evidence and negation guidance. Hot scoring does not require a buyer title when supported need, budget and urgency are present. Low-confidence cases enter review. See per-case evidence in results.json.",
    ]
    (out / "report.md").write_text("\n".join(lines), encoding="utf8")
    print(out)


if __name__ == "__main__":
    main()
