"""Jämför parade, faktiskt körda och manuellt bedömda A/B-svar."""
import argparse
import collections
import json
import math
import statistics
from pathlib import Path

from download_data import ROOT, digest, save_json


def load_run(path, expected):
    records = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        id = row["case_id"]
        if id not in expected or id in records:
            raise ValueError(f"Okänt eller dubblerat case_id: {id}")
        if not isinstance(row.get("answer"), str) or not row.get("run_id") or not row.get("grading_evidence"):
            raise ValueError(f"Svar, run_id eller bedömningsbelägg saknas: {id}")
        latency = row.get("latency_ms")
        if isinstance(latency, bool) or not isinstance(latency, (int, float)) or not math.isfinite(latency) or latency < 0:
            raise ValueError(f"Ogiltig svarstid: {id}")
        for key in ("correct", "citation_correct", "abstention_correct"):
            if row.get(key) is not None and type(row[key]) is not bool:
                raise ValueError(f"{key} ska vara true, false eller null: {id}")
        records[id] = row
    if set(records) != set(expected):
        raise ValueError(f"Körningen saknar {len(set(expected) - set(records))} frågor")
    return records


def compare(a, b, cases, rubric):
    if set(a) != set(b):
        raise ValueError("A och B måste innehålla samma frågor")
    results = {}
    groups = {"all": list(cases)}
    for key in ("project", "category"):
        for value in sorted({str(c[key]) for c in cases.values()}):
            groups[f"{key}:{value}"] = [id for id, c in cases.items() if str(c[key]) == value]
    for name, ids in groups.items():
        result = {"questions": len(ids)}
        for metric, eligibility in (("correct", "eligible_correctness"), ("citation_correct", "eligible_correctness"), ("abstention_correct", "eligible_abstention")):
            valid = [id for id in ids if rubric[id][eligibility]]
            if any(type(run[id].get(metric)) is not bool for run in (a, b) for id in valid):
                raise ValueError(f"Bedömning saknas för berättigad fråga, mätvärde {metric}")
            av = statistics.mean(a[id][metric] for id in valid) if valid else None
            bv = statistics.mean(b[id][metric] for id in valid) if valid else None
            result[metric] = dict(paired_n=len(valid), A=av, B=bv, delta_B_minus_A=bv-av if valid else None)
        for label, run in (("A", a), ("B", b)):
            values = sorted(run[id]["latency_ms"] for id in ids)
            result[f"latency_{label}"] = {"p50_ms": statistics.median(values), "p95_ms": values[math.ceil(.95 * len(values))-1]}
        results[name] = result
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--a", type=Path, required=True)
    parser.add_argument("--b", type=Path, required=True)
    parser.add_argument("--split", choices=("development", "holdout"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    folder = ROOT / "processed/qa/ab"
    study = json.loads((folder / "study.json").read_text())
    for key, path in (("questions_sha256", folder / "questions.jsonl"), ("manifest_sha256", ROOT / "manifest.csv"),
                      ("references_sha256", ROOT / "processed/qa/reviewed_answers.csv")):
        if digest(path) != study[key]:
            raise ValueError(f"Låst underlag har ändrats: {key}. Skapa och granska en ny studieversion.")
    cases = {c["case_id"]: c for c in map(json.loads, (folder / "questions.jsonl").read_text().splitlines()) if c["split"] == args.split}
    rubric = {r["case_id"]: r for r in json.loads((folder / "grading-rubric.json").read_text())}
    a = load_run(args.a, cases)
    b = load_run(args.b, cases)
    save_json(args.output, dict(status="paired_graded_runs", split=args.split, study_sha256=digest(folder / "study.json"),
        a_sha256=digest(args.a), b_sha256=digest(args.b), groups=compare(a, b, cases, rubric),
        note="Beskrivande jämförelse; ingen statistisk signifikans eller appacceptans följer av detta resultat."))


if __name__ == "__main__":
    main()
