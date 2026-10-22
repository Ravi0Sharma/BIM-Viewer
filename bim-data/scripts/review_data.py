"""Återskapa avgränsad källdatagranskning och frågor utan modell-/AI-anrop."""
import collections
import json

from download_data import ROOT, save_json
from validate_data import read_csv, write_csv

data = json.loads((ROOT / "sources.json").read_text())
base = ROOT / "raw/ifc-bench" / data["ifc_bench_revision"]
questions = {r["id"]: r for r in read_csv(base / "questions/ifc-bench-v2.csv")}
cache = {}


def objects(project, model="arc"):
    key = project, model
    if key not in cache:
        path = ROOT / "processed/ifc" / project / f"{model}.objects.jsonl"
        cache[key] = [json.loads(line) for line in path.open()]
    return cache[key]


def inventory(project, model="arc"):
    return json.loads((ROOT / "processed/ifc" / project / f"{model}.json").read_text())


reviews = []
corrections = []


def record(id, status, method, observed, ids=(), unit="", notes="", scope="Hela referenssvaret inom angiven IFC-tolkning"):
    q = questions[str(id)]
    reviews.append(dict(id=str(id), project=q["project"], category=q["category"], status=status, scope=scope,
        method=method, observed=json.dumps(observed, ensure_ascii=False), unit=unit, global_ids="|".join(ids), notes=notes))


def counts(id, project, model, expected):
    rows = [r for r in objects(project, model) if r["type"] in expected]
    actual = dict(collections.Counter(r["type"] for r in rows))
    record(id, "verified" if actual == expected else "inconsistent", "Räkna faktiska instanser per IFC-klass; exkludera portar och rumsstruktur", actual,
        [r["global_id"] for r in rows], "antal", "Avser denna modellfil; summera inte discipliner som unika objekt.")


for id, typ in ((170, "IfcDoor"), (171, "IfcWindow")):
    rows = [r for r in objects("digital_hub") if r["type"] == typ]
    values = [(r["global_id"], key, value) for r in rows for group in r["properties"].values() if isinstance(group, dict)
        for key, value in group.items() if ("fire" in key.lower() or "feuerwider" in key.lower()) and value not in (None, "")]
    record(id, "verified" if not values else "inconsistent", "Sök standard- och lokaliserade brandklassfält i samtliga ärvda/egna psets", {"objects": len(rows), "nonempty_rating_fields": values}, [r["global_id"] for r in rows], notes="Verifierar avsaknad av ifyllda egenskapsfält; ingen brandteknisk bedömning.")

counts(200, "digital_hub", "heating", {"IfcPipeSegment": 914, "IfcPipeFitting": 743, "IfcValve": 65, "IfcSpaceHeater": 63, "IfcPump": 5, "IfcTank": 2, "IfcSensor": 2, "IfcUnitaryEquipment": 1})
counts(225, "digital_hub", "ventilation", {"IfcDuctSegment": 595, "IfcDuctFitting": 538, "IfcAirTerminal": 148, "IfcDamper": 18, "IfcFan": 2, "IfcCoil": 2, "IfcFilter": 2, "IfcDuctSilencer": 2, "IfcAirToAirHeatRecovery": 1, "IfcHumidifier": 1, "IfcInterceptor": 1})
for id, model, typ in ((201, "heating", "IfcPipeSegment"), (213, "plumbing", "IfcPipeSegment"), (226, "ventilation", "IfcDuctSegment")):
    rows = [r for r in objects("digital_hub", model) if r["type"] == typ]
    raw = [r["properties"].get("Abmessungen", {}).get("Länge") for r in rows]
    scale = inventory("digital_hub", model)["length_unit_to_metres"]
    total = sum(v for v in raw if isinstance(v, (int, float))) * scale
    record(id, "inconsistent", "Summera Abmessungen.Länge; projektets LENGTHUNIT är millimeter, normalisera till meter", {"count": len(rows), "missing": sum(v is None for v in raw), "raw_sum": sum(raw), "length_unit_to_metres": scale, "metres": total},
        [r["global_id"] for r in rows], "m", "Källans total i meter stämmer inte. Våningsfördelningen är inte godkänd genom denna totalsumma.", scope="Total längd kontrollerad; fördelning per plan återstår")
    corrections.append(dict(id=str(id), proposed_correction=f"Summa lagrad Länge för {len(rows)} {typ}: {total:.6f} m efter mm→m. Ingen godkänd våningsfördelning.",
        evidence=f"processed/ifc/digital_hub/{model}.objects.jsonl; {model}.json length_unit_to_metres", status="verified_stored_length_total_only"))
for id, model, prefixes in ((211, "heating", {"H_Transport": 38, "H_WP": 2, "H_Wandlung": 2}),
                            (221, "plumbing", {"S_PWH": 16, "S_PWC": 1, "S_Schmutzwasser": 1, "S_Regenwasser": 1}),
                            (235, "ventilation", {"V_Aussenluft": 1, "V_Abluft": 1, "V_Zuluft": 1, "V_Fortluft": 1})):
    systems = inventory("digital_hub", model)["systems"]
    actual = {prefix: sum((s["name"] or "").startswith(prefix) for s in systems) for prefix in prefixes}
    record(id, "verified" if actual == prefixes and sum(actual.values()) == len(systems) else "inconsistent", "Räkna IfcSystem och gruppera efter explicit systemnamn", actual,
        [s["global_id"] for s in systems], "antal", "Systemnamn/funktionstolkning verifierad, inte fysisk flödesriktning eller samordning.")

counts(99, "dental_clinic", "arc", {"IfcSpace": 269})
counts(124, "dental_clinic", "arc", {"IfcDoor": 254})
xray = [r for r in objects("dental_clinic") if r["type"] == "IfcSpace" and "X-RAY" in (r["long_name"] or "")]
record(95, "assumption_required", "Kontrollera samtliga rumsnamn/LongName", [{"name": r["name"], "long_name": r["long_name"]} for r in xray],
    [r["global_id"] for r in xray], "antal", "Ett rum heter X-RAY och en separat IfcSpace heter X-RAY ALCOVE. Kräver definition av vad som räknas som röntgenrum.")
room = next(r for r in xray if r["name"] == "2A12")
height = room["properties"]["PSet_Revit_Dimensions"]["Unbounded Height"]
record(96, "verified" if abs(height - 2.8) < 1e-6 else "inconsistent", "Läs rummet 2A12: Unbounded Height och Limit Offset", height, [room["global_id"]], "m", "Lagrad rumshöjd; ingen mätning av verkligt undertak.")
record(101, "assumption_required", "Läs väntutrymmens IFC-rumsdata; jämför med referensens uttryckliga 0,9–1,5 m²/person-antagande", {"waiting_spaces": [{"name": r["name"], "long_name": r["long_name"]} for r in objects("dental_clinic") if r["type"] == "IfcSpace" and "WAIT" in (r["long_name"] or "").upper()]}, notes="Belägg för area är inte belägg för tillåten personkapacitet.")

with (base / "projects/sixty5/arc.ifc").open("rb") as stream:
    header = stream.read(4096).decode("utf-8", errors="replace").split("DATA;")[0]
record(791, "verified" if all(s in header for s in ("IFC2X3", "21.0.0", "7000 NED FULL", "2019-12-03T09:42:42")) else "inconsistent", "Läs originalets STEP-header, FILE_NAME och FILE_SCHEMA", header)
sixty = inventory("sixty5")
record(790, "not_checked", "Räkna IfcBuildingStorey och IfcSpace; övriga delpåståenden inte verifierade", {"storeys": len(sixty["storeys"]), "spaces": sixty["product_classes"].get("IfcSpace")}, notes="19 plan och 110 IfcSpace är belagda. Bostadsklassificering, 17 bostadsplan och 57 m höjd kräver separat kontroll.")
record(793, "not_checked", "Inventera rum och våningar; ingen separat geometrisk bruttoareakalkyl utförd", {"storeys": sixty["storeys"][:2]}, notes="Approximerade bostadsareor är inte granskat facit.")
record(811, "assumption_required", "Inventera 110 IfcSpace och jämför referensens 16 bostadsplan med ID 790:s 17", {"spaces": sixty["product_classes"].get("IfcSpace")}, notes="IfcSpace är inte automatiskt en verifierad bostad. Definition och antal bostadsplan är inte fastställda.")

spaces = [r for r in objects("duplex") if r["type"] == "IfcSpace"]
expected_names = {f"{h}{floor}{n:02d}" for h in ("A", "B") for floor in (1, 2) for n in range(1, 6)} | {"R301"}
actual_names = {r["name"] for r in spaces}
record(240, "verified" if actual_names == expected_names else "inconsistent", "Lista samtliga IfcSpace.Name utan översättning", sorted(actual_names), [r["global_id"] for r in spaces])
levels = inventory("duplex")["storeys"]
floor0 = next(r for r in levels if r["name"] == "Level 1")
floor1 = next(r for r in levels if r["name"] == "Level 2")
height = floor1["elevation_metres"] - floor0["elevation_metres"]
record(244, "verified" if abs(height - 3.1) < 1e-6 else "inconsistent", "Skillnad mellan IfcBuildingStorey.Elevation för Level 1 och Level 2, normaliserad till meter", height, [floor0["global_id"], floor1["global_id"]], "m")
room = next(r for r in spaces if r["name"] == "A203")
record(239, "assumption_required", "Läs A203:s Unbounded Height och Limit Offset", room["properties"]["PSet_Revit_Dimensions"]["Unbounded Height"], [room["global_id"]], "m", "Lagrat värde är 2,60 m; referensen anger 2,58 m. Ett faktiskt undertak kan skilja från obunden rumshöjd; geometrisk kontroll återstår.")
record(238, "assumption_required", "Granska referensens uttryckliga uppskattning; inventera tillgängliga rumsareor", {"spaces": len(spaces)}, notes="350 m² är en uppskattning, inte verifierad bruttoarea.")
record(241, "assumption_required", "Läs koordinatkontexter och nordriktning i IFC; skilj projektnord från geografisk norr", inventory("duplex")["coordinate_contexts"], notes="Avsaknad av georeferering bevisar inte att fasadräkning alltid är omöjlig. Fastställ avsedd norddefinition först.")
record(243, "assumption_required", "Kontrollera dörrindex och frågans krav på tillgänglighetsbedömning", {"doors": inventory("duplex")["product_classes"]["IfcDoor"]}, notes="Tillämpligt regelverk, fri passage, användning och bedömningskriterium saknas. Referensens kategoriska nej är inte verifierat modellfaktum.")
assert len(reviews) == 25 and len({r["id"] for r in reviews}) == 25
write_csv(ROOT / "processed/qa/reviewed_answers.csv", reviews)
write_csv(ROOT / "processed/qa/answer_corrections.csv", corrections)
save_json(ROOT / "reports/answer-review-summary.json", dict(reviewed=len(reviews), statuses=dict(collections.Counter(r["status"] for r in reviews)), method="Deterministiska IFC-kontroller plus uttryckligt avgränsad manuell tolkning; ingen LLM-domare."))

# LTU: filnamnet identifierar bedömningens objekt; IFC:s generiska Name gör det inte.
assessments = read_csv(ROOT / "raw/se-ltu/15829603/Object Assessments.csv")
mapping = []
for assessment in assessments:
    name = assessment["Object Designation"]
    path = ROOT / "processed/ifc/se-ltu" / f"{name}.objects.jsonl"
    if not path.exists():
        mapping.append(dict(csv_designation=name, file="", global_id="", status="unresolved", differences="Ingen exakt filnamnsmatchning; ingen automatisk ommappning"))
        continue
    rows = [json.loads(line) for line in path.open()]
    candidates = [r for r in rows if r["type"] in ("IfcDoor", "IfcWindow")]
    if len(candidates) != 1:
        mapping.append(dict(csv_designation=name, file=f"{name}.ifc", global_id="", status="ambiguous", differences=f"{len(candidates)} kandidater"))
        continue
    obj = candidates[0]
    props = obj["properties"]
    reclaimed = props.get("Pset_ReclaimedComponent", {})
    condition = props.get("Pset_Condition", {})
    differences = {}
    for csv_key, ifc_value in (("Est. Material", reclaimed.get("EstMaterial")), ("Main Colour", reclaimed.get("Color")),
                               ("Condition", condition.get("AssessmentCondition")), ("Assessment Time", condition.get("AssessmentDate"))):
        if assessment[csv_key] != ifc_value:
            differences[csv_key] = {"csv": assessment[csv_key], "ifc": ifc_value}
    if name not in (obj["name"], obj["description"]):
        differences["object_name"] = {"csv": name, "ifc": obj["name"]}
    mapping.append(dict(csv_designation=name, file=f"{name}.ifc", global_id=obj["global_id"], status="mapped_by_exact_filename_and_single_object",
        differences=json.dumps(differences, ensure_ascii=False)))
write_csv(ROOT / "processed/qa/ltu_object_mapping.csv", mapping)
ifc_names = {p.stem for p in (ROOT / "raw/se-ltu/15829603").glob("*.ifc") if not p.stem.startswith("Pset_")}
save_json(ROOT / "reports/ltu-mapping-summary.json", dict(csv_rows=len(assessments), mapped=sum(r["status"].startswith("mapped") for r in mapping),
    unresolved=[r for r in mapping if r["status"] == "unresolved"], ifc_without_exact_csv=sorted(ifc_names - {r["Object Designation"] for r in assessments}),
    note="Window s01 o06 i CSV och Window s02 o06.ifc har olika ID. Samband antas inte. Materialskillnader och generiska namn bevaras."))
print(json.dumps({"reviewed": len(reviews), "statuses": dict(collections.Counter(r["status"] for r in reviews)), "ltu_mapped": sum(r["status"].startswith("mapped") for r in mapping)}, ensure_ascii=False))
