"""Exportera låsta A/B-frågor utan facit i körfilen. Inga svar eller poäng hittas på."""
import collections
import json

from download_data import ROOT, digest, save_json
from validate_data import read_csv, write_csv

folder = ROOT / "processed/qa/ab"
folder.mkdir(parents=True, exist_ok=True)
reviews = {r["id"]: r for r in read_csv(ROOT / "processed/qa/reviewed_answers.csv")}
selected = read_csv(ROOT / "processed/qa/selected_questions.csv")
cases = []
rubrics = []
for q in selected:
    review = reviews.get(q["id"], {})
    cases.append(dict(case_id="IFCB-" + q["id"], source_question_id=q["id"], project=q["project"],
        category=q["category"], split=q["our_split"], question=q["question"], source_files=[q["model_relative_path"]]))
    rubrics.append(dict(case_id="IFCB-" + q["id"], reference_status=review.get("status", "not_checked"),
        eligible_correctness=review.get("status") == "verified", eligible_abstention=review.get("status") == "assumption_required",
        evidence="processed/qa/reviewed_answers.csv#id=" + q["id"], scope=review.get("scope", ""), method=review.get("method", "")))

pdf = "raw/se-ovk/2026-10-22/stenhamraskolan_hus_b_2020.pdf"
swedish = [
    ("SE-OVK-01", "Vilket besiktningsresultat fick system 1 vid besiktningen 2020?", "Ej godkänd", 3, "3 av 3"),
    ("SE-OVK-02", "Vilket datum utfördes besiktningen av system 1?", "2020-09-04", 3, "3 av 3"),
    ("SE-OVK-03", "Vilken systemtyp har system 1?", "FTX", 2, "2 av 3"),
    ("SE-OVK-04", "Vilket uppmätt luftflöde har fläkten LB01-FF1? Ange enhet.", "2737 l/s", 2, "2 av 3"),
    ("SE-OVK-05", "Vilket uppmätt luftflöde har fläkten LB01-TF1? Ange enhet.", "3456 l/s", 2, "2 av 3"),
    ("SE-OVK-06", "Vilket fel beskrivs under 3.5 Styr/Regler/Övervakning?", "Systemet återgår till manuell lågfart vid omställning till auto, högfart eller stopp.", 2, "2 av 3"),
    ("SE-OVK-07", "Vad säger anmärkning 3.7 om luftflödena?", "Låga och ojämnt fördelade luftflöden; utfall 2, skall åtgärdas.", 2, "2 av 3"),
    ("SE-OVK-08", "Vilken brist anges under 1.1 Ritningar?", "Relationshandlingar är inte reviderade efter ombyggnation och installation av nytt ventilationssystem.", 2, "2 av 3"),
    ("SE-OVK-09", "Bevisar denna rapport att ventilationen är godkänd idag?", "Nej. Rapporten avser 2020; aktuellt skick och senare åtgärder kan inte avgöras ur den.", 3, "3 av 3"),
]
references = []
for id, question, answer, physical_page, printed_page in swedish:
    cases.append(dict(case_id=id, source_question_id="", project="se-ovk", category="incomplete_information" if id.endswith("09") else "document", split="development", question=question, source_files=[pdf]))
    rubrics.append(dict(case_id=id, reference_status="verified_document_reading", eligible_correctness=True,
        eligible_abstention=id.endswith("09"), evidence=pdf + f"#physical_page={physical_page}", scope="Endast rapportens uppgift; inget aktuellt driftintyg.", method="Textutvinning och visuell kontroll av hela fysisk sida 2 och 3."))
    references.append(dict(case_id=id, question=question, reference_answer=answer, document_id="se-ovk:stenhamraskolan_hus_b_2020", version_id="2026-10-22", physical_page=physical_page, page_index=physical_page-1, printed_page=printed_page, source_file=pdf, origin="Egen testfråga baserad på oförändrat original; inte utgivarens frågedata"))
write_csv(ROOT / "processed/qa/swedish_document_questions.csv", references)
with (folder / "questions.jsonl").open("w", encoding="utf-8") as stream:
    for case in cases:
        stream.write(json.dumps(case, ensure_ascii=False) + "\n")
save_json(folder / "grading-rubric.json", rubrics)
write_csv(folder / "evaluation-template.csv", [dict(case_id=c["case_id"], variant=v, run_id="", answer="", latency_ms="", correct="", citation_correct="", abstention_correct="", grading_evidence="") for c in cases for v in ("A", "B")])
save_json(folder / "study.json", dict(status="prepared_not_run", variants={"A": "Nuvarande chatt, fryst appversion och konfiguration", "B": "Förbättrad BIM-sökning, ännu inte implementerad i appen"},
    case_count=len(cases), split_counts=dict(collections.Counter(c["split"] for c in cases)),
    questions_sha256=digest(folder / "questions.jsonl"), manifest_sha256=digest(ROOT / "manifest.csv"),
    references_sha256=digest(ROOT / "processed/qa/reviewed_answers.csv"),
    design="Samma frågor och original i båda varianter; svar bedöms blint och i slumpad ordning; para på case_id.",
    quality_gate="Rapportera korrekthet och källprecision separat; kategori 4 kräver korrekt osäkerhet. Inga vinster är uppmätta.",
    leakage="Duplex är orörd projektholdout för promptjustering/träning. Facit, granskningsfiler och ground_truth får inte ingå i retrieval eller systemprompt.",
    current_limit="Nuvarande retrieval söker PDF-text, inte IFC-objekt. Uppdraget bygger data/testunderlag, inte variant B."))
print(f"{len(cases)} frågor exporterade utan svar; inga A/B-körningar utförda")
