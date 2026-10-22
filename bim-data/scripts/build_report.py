"""Bygg svenska leveransguider från faktiska register och kontrollresultat."""
import json
from pathlib import Path

from download_data import ROOT, PROJECTS, digest, save_json
from validate_data import read_csv


def write(relative, text):
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip() + "\n", encoding="utf-8")


data = json.loads((ROOT / "sources.json").read_text())
rows = read_csv(ROOT / "manifest.csv")
summary = json.loads((ROOT / "reports/validation-summary.json").read_text())
review = json.loads((ROOT / "reports/answer-review-summary.json").read_text())
ltu = json.loads((ROOT / "reports/ltu-mapping-summary.json").read_text())
qa = json.loads((ROOT / "processed/qa/summary.json").read_text())
revision = data["ifc_bench_revision"]
if not any(s["source_id"] == "ifc-bench" for s in data["sources"]):
    data["sources"].append(dict(source_id="ifc-bench", publisher="Sylvain Hellin et al.", country=None, language="en",
        source="https://huggingface.co/datasets/sylvainHellin/ifc-bench", original_source="https://huggingface.co/datasets/sylvainHellin/ifc-bench",
        distribution_mirror=False, revision=revision, accessed_at=data["accessed_at"], retrieved_at=None,
        rights_status="CC BY 4.0", rights_evidence=f"raw/ifc-bench/{revision}/LICENSE",
        purpose="Originalfrågor, referenssvar, split och distributionsmetadata", limitations="Referenssvar är inte automatiskt facit. Modellernas egna licenser gäller separat."))
for source in data["sources"]:
    if source["source_id"] == "ifc-bench":
        source.update(revision=revision, rights_evidence=f"raw/ifc-bench/{revision}/LICENSE")
    source_rows = [r for r in rows if r["source_id"] == source["source_id"]]
    if source_rows:
        first = min(r["downloaded_at"] for r in source_rows)
        source["accessed_at"] = source.get("accessed_at") or first
        source["retrieved_at"] = source.get("retrieved_at") or first
save_json(ROOT / "sources.json", data)
qa_path = ROOT / "raw/ifc-bench" / revision / "questions/ifc-bench-v2.csv"
published_qa_hash = "2e84f2f19e70dafce55f64f27e1527d66b286ead3315dac57a1ba3c1fdcb2315"
readme = (ROOT / "raw/ifc-bench" / revision / "README.md").read_text()
if published_qa_hash not in readme or digest(qa_path) != published_qa_hash:
    raise ValueError("QA:s publicerade README-checksumma matchar inte")
save_json(ROOT / "reports/integrity.json", dict(qa_readme_sha256=published_qa_hash, qa_checksum_matches=True,
    externally_checked=[{"relative_path": r["relative_path"], "method": r["notes"]} for r in rows if r["notes"].startswith("publicerad")],
    local_hash_only=[r["relative_path"] for r in rows if r["notes"].startswith("Endast lokal") and r["relative_path"] != str(qa_path.relative_to(ROOT))]))

inventories = {p: json.loads((ROOT / "processed/ifc" / p / "inventory.json").read_text()) for p in (*PROJECTS, "se-ltu")}
plans = {p: [r for r in rows if r["project_id"] == p] for p in PROJECTS}
table = "| Projekt | IFC | Byte IFC | Parsade | IfcProduct | Geometriobjekt |\n| --- | ---: | ---: | ---: | ---: | ---: |\n"
for project in PROJECTS:
    files = [r for r in plans[project] if r["format"] == "ifc"]
    inv = inventories[project]
    table += f"| [{project}](docs/datasets/{project}.md) | {len(files)} | {sum(int(r['size_bytes']) for r in files):,} | {len(inv)}/{len(files)} | {sum(i['product_count'] for i in inv):,} | {sum(i['geometric_product_count'] for i in inv):,} |\n"

tests = {
    "digital_hub": "Samläs arc/heating/plumbing/ventilation i en separat testbyggnad. Växla disciplin och plan, välj ett känt GlobalId och spara/återställ kamera. Kontrollera chattens antal värmekomponenter mot granskat fråga-ID 200 och system mot 211/221/235. Värmerörens lagrade längdsumma är cirka 1 207,377 m, inte referensens 1 207 377,10 m.",
    "sixty5": "Importera arkitektur och en disciplin i taget med särskild storleks-/resurskonfiguration. Kontrollera 19 IfcBuildingStorey, 110 IfcSpace och 1 049 IfcDoor i arkitektur. IfcSpace är inte i sig bevis för en bostad. Mät faktisk importtid, toppminne och bildfrekvens på samma maskin i A/B; sådana prestandamått är ännu inte körda.",
    "dental_clinic": "Fråga om antal rum och dörrar: 269 IfcSpace och 254 IfcDoor i arc.ifc. Kontrollera rum 2A12:s lagrade höjd 2,80 m. Röntgenrum kräver räknedefinition eftersom X-RAY ALCOVE är separat IfcSpace. MEP-filen är blockerad för import i denna parsermiljö.",
    "duplex": "Använd som projektbaserat generaliseringstest efter fryst prompt/implementation. Kontrollera samtliga 21 rumsnamn och 3,10 m mellan Level 1 och Level 2. Datarevision här är tillåten; använd inte holdoutfrågor/facit för promptjustering eller träning.",
}
coordination = {}
for project in PROJECTS:
    source = next(s for s in data["sources"] if s["source_id"] == project)
    inv = inventories[project]
    local = f"../../raw/ifc-bench/{revision}/projects/{project}"
    text = f"# {project}\n\n{source['purpose']}. Hämtat {source['retrieved_at']} från IFC-Bench som distributionsspegel, commit `{revision}`. Utgivare: {source['publisher']}. [Originalkälla]({source['original_source']}).\n\n"
    text += "## Innehåll och kontroller\n\n| Fil | Byte | Disciplin | Kontroll |\n| --- | ---: | --- | --- |\n"
    for row in plans[project]:
        filename = Path(row["relative_path"]).name
        text += f"| [{filename}]({local}/{filename}) | {int(row['size_bytes']):,} | {row['discipline'] or 'Metadata/förhandsbild'} | {row['validation_status']} |\n"
    text += "\n## Konkret användning\n\n" + tests[project] + "\n\n"
    text += "## Enheter, plan och samordning\n\n| Fil | Schema | Längdenhet till meter | Plan | Geometristickprov | Fel i stickprov/placering |\n| --- | --- | ---: | ---: | ---: | ---: |\n"
    coordination[project] = []
    for i in inv:
        text += f"| {Path(i['relative_path']).name} | {i['schema']} | {i['length_unit_to_metres']} | {len(i['storeys'])} | {len(i['geometry_samples'])} | {len(i['errors'])} |\n"
        coordination[project].append({k: i[k] for k in ("relative_path", "schema", "length_unit_to_metres", "storeys", "placement_origins_bounds_metres", "sample_geometry_bounds_metres", "coordinate_contexts", "map_conversions", "alignment_status")})
    text += f"\nFullständigt [inventarium](../../processed/ifc/{project}/inventory.json) och objektrader (`*.objects.jsonl`) innehåller GlobalId, typ, ärvda/egna psets, placering i meter, system och plan. IFC2x3:s generiska flödesklasser kompletteras med `type_entity_class` och `predefined_type`; lita inte enbart på `IfcPipeSegment`. Högst 24 geometriobjekt per fil har triangulerats; triangelantal/bounds gäller stickprov. IfcProduct omfattar även rum, portar och öppningar, och är inte antal unika fysiska delar.\n\n"
    text += "Visuell samordning, fullständig geometri, verklig mobilprestanda och appimport är inte godkända av denna inventering. Ingen matchad svensk ritning, besiktningsrapport, skadebild eller kronologisk revision har belagts för byggnaden.\n\n"
    text += f"## Rättigheter\n\nModell: **{source['rights_status']}**, kontrollerat mot hämtad [license.txt]({local}/license.txt) och [modellkort]({local}/model_card.md). Frågor/kort från IFC-Bench: CC BY 4.0. Bevara attribution och licens vid användning. Modellkort och spegel är inte två olika byggnader. Se [attribution](../../ATTRIBUTION.md).\n"
    write(f"docs/datasets/{project}.md", text)
save_json(ROOT / "reports/model-coordination.json", coordination)

write("docs/datasets/ifc-bench.md", f"""
# IFC-Bench: frågor och metadata

Utgivare: Sylvain Hellin et al. [Källa](https://huggingface.co/datasets/sylvainHellin/ifc-bench). Låst commit `{revision}`; samtliga fyra modellprojekt kommer från samma version. Original: `raw/ifc-bench/{revision}/questions/`.

Originalfilen har **{qa['original_rows']} rader**, samtliga med unikt stabilt ID. Aktiv fil har **{qa['selected_rows']} frågor**: DigitalHub 102, Sixty5 115, Dental Clinic 43, Duplex 69. Övriga projekt finns endast i det lilla oförändrade frågeoriginalet; deras modeller hämtades inte. ID 21 är avsiktligt borttaget av utgivaren. README:s olika antal 1 026/1 027 beskriver olika versioner; vi använder observerat antal.

Varför: jämföra objektfrågor, summeringar, geometri och korrekt osäkerhet i chatt. `ground_truth` är referenssvar. [25 granskningar](../../processed/qa/reviewed_answers.csv): 13 verified, 3 inconsistent, 7 assumption_required, 2 not_checked. De tre avvikande längdsvaren finns separat i [korrigeringar](../../processed/qa/answer_corrections.csv); de ersätter inte originalet. Övriga 304 frågor är inte kontrollerat facit.

Eget test: lås A/B-konfiguration, fråga om 269 rum/254 dörrar i Dental Clinic och kontrollera rätt GlobalId/modellrevision som belägg. Prova sedan frågor som saknar säkra uppgifter och granska att antaganden framgår. Se [A/B-protokollet](../ab-test.md).

Utgivarens split efter filtrering: **159 train, 170 test**, 329 matchade ID, inga olösta filreferenser. Vår separata split: **260 utveckling, 69 holdout (hela Duplex)**. Ingen promptjustering/träning på Duplex. [Räkningar](../../processed/qa/summary.json), [aktiv CSV](../../processed/qa/selected_questions.csv), [egen split](../../processed/qa/our_project_split.csv).

Frågor, dokumentation och modellkort: CC BY 4.0 enligt sparad README/LICENSE. Modeller har egna projektlicenser. Källans publicerade SHA-256 för v2 matchar hämtad fil: `2e84f2f19e70dafce55f64f27e1527d66b286ead3315dac57a1ba3c1fdcb2315`.

Nio oberoende geometristickprov, de tre längsta raka segmenten per DigitalHub-disciplin, stödjer millimeter→meter-tolkningen av lagrad Länge. [Metod, GUID och avvikelser](../../reports/length-unit-evidence.json). Detta är inte en full geometrisk längdmängdning eller godkänd våningsfördelning.
""")
write("docs/datasets/se-skr.md", """
# SKR: svenska ritningsexempel

[Utgivare och rättighetsuppgift](https://skr.se/byggandeochbostaderplanering/exempelritningarforbygglov.9178.html). Hämtat 22 oktober 2026. Fyra PDF-original och sparad källsida finns i [raw/se-skr/2026-10-22](../../raw/se-skr/2026-10-22). Manifestet behåller originalnamn, URL, storlek och hash. Planer: nybyggnad 2 sidor, tillbyggnad 2; fasad 2, sektion 1.

Varför: svensk måttsättning, rumsnamn, symboler, markeringar, dörrräkning och mätning. Första testet: öppna nybyggnadens entréplan (fysisk sida 1, ritning A-03), kalibrera mellan ändmarkeringarna för 12 800 mm och mät motsvarande höjd 9 400 mm. Spara markering och öppna samma dokumentversion igen. Försök inte behandla nybyggnad/tillbyggnad som ett kronologiskt revisionspar.

Alla sju sidor är vektorritningar med text som konturer, **utan extraherbar text**. OCR eller manuell avläsning behövs för textfrågor. Vektorlinjer och bilder finns kvar för visning/mätning. Alla sju har visuellt avläst 1:100 (A3), kontrollerat mot verklig vektor mellan måttstreck. Uppmätta skalnämnare cirka 99,98–100,03; största relativa avvikelse under 0,03 %. Kontrollens tolerans var 1 %. [Ändpunkter och resultat](../../reports/skr-scale-checks.json). Kalibrering ska fortfarande göras per sida i appen; detta är ett datakontrollresultat.

Rättigheter: SKR anger fri användning och spridning i sammanhanget kommunernas bygglovsinformation samt möjlighet att bearbeta material för kommunernas behov. Uppgiften är sparad i `source.html`. Ingen CC-licens anges; villkorets sammanhang ska följa med. Ritningar av Willers Arkitekter AB enligt ritningshuvuden. Ingen matchad IFC/installation är belagd.

[Sidregister, extrakt och läsbilder](../../processed/pdf/se-skr). Skalgranskning och textstatus hålls separata. Tomt textutdrag betyder inte tom ritning.
""")
write("docs/datasets/se-ltu.md", f"""
# LTU: återbrukade byggnadsdelar med skick

Spett, Max; Gamez, Oscar; Luciani, Andrea, Luleå tekniska universitet. [Zenodo-post 15829603](https://zenodo.org/records/15829603), DOI 10.5281/zenodo.15829603. Version/publicering 2025-07-07, hämtat 22 oktober 2026. Svensk forskningskälla; objektbeskrivningar på engelska.

Hämtat **11 objekt-IFC**, en IFC-egenskapsdefinition, `Object Assessments.csv` och postens JSON-metadata: [original](../../raw/se-ltu/15829603). Samtliga 13 publicerade filers MD5 har jämförts med Zenodos API och matchar. Metadatafilens SHA-256 är lokal; kalla den inte extern källverifiering.

Varför: testa objektval, informationsruta, bedömningsdatum, skick och källkoppling. Det är lösa dörrar/fönster, inte en hel byggnad. Exempel: `Door s00 o01.ifc` har GlobalId `1vSrPEo31DsOCmAbf0urkH`; CSV och IFC anger Good, 2023-07-12 och bland annat saknat dörrhandtag/flagad färg. Visa bedömningen som dokumenterad uppgift; placera inte objektets skada i någon huvudbyggnad.

**{ltu['mapped']}/11 CSV-rader** kan mappas genom exakt filnamn och en enda IfcDoor/IfcWindow i filen. IFC Name är ofta generiskt och kan inte ensamt identifiera objektet. CSV har `Window s01 o06`; hämtad IFC heter `Window s02 o06.ifc`. Sambandet lämnas olöst. För `Door s00 o01` anger CSV material Fir medan IFC anger Pine. Värdena bevaras, inget väljs som sant utan granskning. Alla jämförda skillnader finns i [mappningstabellen](../../processed/qa/ltu_object_mapping.csv) och [sammanställningen](../../reports/ltu-mapping-summary.json).

Första test: välj nämnda dörr via GlobalId; informationsrutan visar originalets skick och datum, länkar rätt underlag och redovisar materialkonflikten. Inga verkliga skadebilder eller placering i en byggnadsmodell ingår. IFC-egenskapsdefinitionen har inga IfcProduct och är avsiktligt inget visningsobjekt.

Licens: **CC BY-SA 4.0**, verifierat i [postens metadata](../../raw/se-ltu/15829603/record.json), `metadata.license.id=cc-by-sa-4.0`. Bevara attribution och delningsvillkor. [Inventarium](../../processed/ifc/se-ltu/inventory.json).
""")
write("docs/datasets/se-ovk.md", """
# OVK: verkliga svenska ventilationsrapporter

Hämtat 22 oktober 2026 från Ekerö kommun och Malung-Sälens kommun. Exakta ursprungs-URL:er och originalnamn finns i [manifestet](../../manifest.csv); [lokala original](../../raw/se-ovk/2026-10-22). Rapporterna avser 2020 respektive 2017, inte dagens tekniska status.

Varför: svensk dokumentchatt med rapporttext, systembeteckningar, tabeller, luftflöden, anmärkningar och exakt sidkälla. De hör inte till DigitalHub/Sixty5.

Ekeröfilen `stenhamraskolan_hus_b_2020.pdf` har fyra fysiska sidor. Sida 1–3 är tryckta 1–3 av 3; fysisk sida 4 är separat luftflödesprotokoll med tryckt sidnummer 1. Sökbar text finns på alla fyra. Fysisk sida 2 anger system 1, FTX, LB01-FF1 2 737 l/s och LB01-TF1 3 456 l/s; anmärkningar gäller manuell lågfart och låga/ojämna luftflöden. Fysisk sida 3 anger Ej godkänd, besiktningsdatum 2020-09-04. Dessa hela sidor har visuellt jämförts med texten.

Första test: ställ [egna svenska testfrågor](../../processed/qa/swedish_document_questions.csv), kontrollera svar, enhet och fysisk sida 2/3. Öppna källan i chatt och bekräfta rätt dokumentversion. Fråga även om rapporten bevisar dagens godkännandestatus: korrekt svar behöver avstå från den slutsatsen. Inga kontaktuppgifter ingår i frågorna.

`malung_salen_2017.pdf` har nio rasterbildsidor utan extraherbar text. **OCR ej utförd**. Använd som negativt parser-/OCR-prov; inga sakfrågor eller facit har skapats från osedd text.

Rättighetsstatus **public_access_only**: offentlig nedladdning har belagts, öppen licens har inte belagts. Original och fulltext hålls lokalt och utanför publikt distribuerat datakit. Ingen kontakt eller ytterligare rättighetsutredning har gjorts. [Sidregister och extrakt](../../processed/pdf/se-ovk).
""")

write("ATTRIBUTION.md", "# Attribution och rättighetsunderlag\n\nHämtat 22 oktober 2026. Modellernas egna licenser ersätts inte av IFC-Benchs datasetlicens. OVK:s offentlighet är ingen öppen licens.\n\n" + "\n".join(
    f"- **{s['source_id']}**: {s['publisher']}. Rättighet: {s['rights_status']}. Originalkälla: {s['original_source']}. Version: `{s['revision']}`. Sparat belägg: `{s.get('rights_evidence') or 'Ingen uttrycklig öppen licens belagd'}`."
    for s in data["sources"]) + "\n\nIFC-Bench: Hellin et al., *Agentic Search for BIM Information Extraction: Systematic Evaluation*, Automation in Construction 192 (2026), 107260, DOI 10.1016/j.autcon.2026.107260 enligt hämtad README. Bevara även varje hämtad license.txt. SKR:s ritningshuvuden anger Willers Arkitekter AB; användningsuppgiftens kommunala sammanhang följer med i källsidan. LTU: Spett, Gamez och Luciani, DOI 10.5281/zenodo.15829603.\n")

write("docs/mvp-coverage.md", """
# MVP-täckning: dataunderlag, inte godkända appkrav

| Funktion / krav | Källa och lokala filer | Konkret prov | Belägg/facit | Återstår |
| --- | --- | --- | --- | --- |
| Flera PDF-plan R1.1/R1.3 | se-skr, `raw/se-skr/2026-10-22/*plan.pdf` | Växla entré/övre plan, spara sida | 2 fysiska sidor per planfil; ritningsnummer i skalprotokoll | Explicita byggnadsplan-ID i appen |
| A/V/VS och flera BIM R1.2–R1.3 | digital_hub, sixty5, `raw/ifc-bench/<SHA>/projects/` | Samläs discipliner med fryst kamera | Faktiska filer, schema/enheter/GlobalId/plan i inventarium | Visuell/geodetisk samordning och appimport |
| Avlopp/dränering R1.4 | DigitalHub plumbing, objektindex/system | Välj S_Schmutzwasser/S_Regenwasser och granska lutning | Namngivna spill-/regnvattensystem; lutningsfält finns | Markdränering, fysisk riktning och full geometrisk lutningskontroll |
| Objekt-/rumsfrågor R2.1/T15 | Fyra IFC-projekt, `processed/qa/selected_questions.csv` | Samma 329 frågor i A och B | 25 granskade, endast 13 verified; korrigeringar separata | B:s IFC-retrieval saknas i appen; 304 ogranskade |
| Svensk dokumentchatt R2.1–R2.2 | se-ovk, Ekerö-PDF, `processed/qa/swedish_document_questions.csv` | Fråga om flöde/anmärkning och öppna fysisk sida 2/3 | 9 egna frågor med sidbelägg | Malung-Sälen kräver OCR; liveAI ej kört |
| Versionsbundna källor R2.3 | Oföränderliga original och manifesthash | Uppdatera en separat märkt testkopia och öppna historisk källa | Identitet/version finns; ingen verklig källrevision hämtad | Revisionsfixtur får inte beskrivas som äkta historik |
| Rapportfel och modell från ritning R2.4–R2.5 | se-ovk respektive se-skr som separata prov | Granska preliminärt förslag och källa | Svensk rapport/ritning, inga matchade IFC-par | Säker felplacering och ritning→modell-facit saknas |
| Förstaperson/navigation R3.1 | duplex, digital_hub IFC | Gå mellan rum; chattfokus får inte flytta kamera | Rums-/objekt-ID och geometri finns | Verkligt browserprov på dessa filer |
| Problemplats/kamera R3.2/R3.4/P1 | IFC GlobalId och PDF-sida | Skapa tydligt märkt testärende, återöppna samma plats | Objekt- och versionsidentitet finns | Verkliga skadeärenden/positioner saknas |
| Beskrivning/bilagor R3.3/P2–P3 | LTU, se-ovk separat | Länka relevant underlag i rätt testbyggnad | Äkta skickbeskrivningar/rapporter | Verkliga skadefoton och samhörande BCF saknas |
| Informationsruta R4.1–R4.3 | LTU IFC/CSV, `processed/qa/ltu_object_mapping.csv` | Välj dörr via GUID; visa skick och källskillnad | 10 exakt mappade av 11 CSV-rader | Namnkonflikt för o06 och materialskillnader |
| PDF-markering/sparande R5.1–R5.2 | se-skr ritningar | Markera, spara, öppna rätt sida/version | 7 riktiga sidor med läsbilder | Appflöde ej kört med dessa data |
| Kalibrering/mått R5.3–R5.4 | se-skr, `reports/skr-scale-checks.json` | Kalibrera utsatt mått, mät längd/area/omkrets | Ett verifierat linjemått per sida; cirka 1:100 | Oberoende areafacit och full verktygsacceptans |
| Räkna objekt R5.5 | se-skr och IFC-dörrar | Markera dörrar i plan; jämför med relevant IFC endast inom samma källa | IFC-antal belagt, inga matchade SKR-IFC | Manuellt dörrfacit för PDF ännu inte upprättat |
| Revisionsjämförelse R6.1–R6.3 | Inget verifierat kronologiskt par | Använd senare separat märkt fixtur | Inget äkta revisionsfacit | Riktiga revisionspar saknas; ny-/tillbyggnad är inget bevisat par |
| Mobil/prestanda | Duplex 12,8 MB IFC mot Sixty5 839,9 MB IFC | Samma enhet/nät; mät importtid, minne, FPS | Bytes, objekt, geometriantal och stickprovstrianglar inventerade | Full geometri, mobil och konverteringsprestanda ej uppmätt |

Samtliga sökvägar utgår från `bim-data/`. Exakt SHA och filer finns i [manifestet](../manifest.csv). Jämför inte resultat som bygger på olika filversioner eller kalla ett parse-resultat ett godkänt appkrav.
""")
write("docs/data-gaps.md", """
# Kända luckor och konsekvenser

- **Dental Clinic mep.ifc:** publicerad SHA-256 och storlek matchar, men IfcOpenShell 0.9.0.post1 ger `Syntax error during parse, check logs`, logg `token 0.0`. Originalet bevarat; ingen reparation eller alternativ nedladdning gjord. Arkitektur/konstruktion fungerar. MEP får inte räknas som användbart importunderlag i denna miljö.
- **OCR:** Malung-Sälens 9 sidor är raster. SKR:s 7 sidor har vektorkonturer utan extraherbar text. Textchatten behöver OCR/manuell granskning; visning och mätning kan provas redan nu. OCR har inte körts.
- **Referensfel:** DigitalHub ID 201/213 har längder i mm som referensen kallar meter. ID 226:s ventilationslängd stämmer inte heller med summerad lagrad Länge. Korrigeringar gäller endast lagrade totalsummor, inte våningsfördelning. 25 svar granskade; 304 övriga inte verifierade.
- **LTU-identitet:** CSV Window s01 o06 och IFC Window s02 o06 är inte automatiskt samma objekt. 10 av 11 CSV-rader mappade. Material- och namnkonflikter finns; båda originalvärden ska visas/bevaras.
- **Samordning:** placeringar, enheter, plan, orienteringsmatriser och stickprovsbounds är sparade. Visuell federation och eventuell CRS-inpassning återstår. Boundsöverlagring bevisar inte samordning. Alla geometrisiffror för trianglar gäller högst 24 objekt per fil.
- **Vatten/lutning:** DigitalHub har explicit S_Schmutzwasser och S_Regenwasser. Lutningsfält finns i vissa rör. Markdränering, lutningsenhet, samtliga flödesriktningar och projekterad geometrisk lutning är inte fullständigt verifierade.
- **Importerbar storlek:** appens standard är 100 MB per fil. Sixty5 arc/plumbing/ventilation och Dental Clinic mep överskrider 100 MiB. Börja med Duplex/DigitalHub; större prov kräver särskild testkonfiguration, uppmätt resursbudget och workergränser. Datakitet ändrar ingen appkonfiguration.
- Matchade PDF-planer och BIM för samma huvudbyggnad saknas. Även par för ritning→modell saknas. Svenskt underlag får inte kopplas till huvudbyggnader som faktisk projektdokumentation.
- Verifierade kronologiska ritningsrevisioner och kända förändringar saknas. QA-versioner och nybyggnad/tillbyggnad är inte byggnadsrevisioner.
- Verkliga skadefoton/rapporter med verifierad modellposition, samhörande BCF och ärendebilagor saknas. Inga sådana ärenden har uppfunnits.
- **A/B:** nuvarande chatt söker PDF-text; förbättrad IFC/BIM-retrieval är inte byggd genom detta uppdrag. Inga A/B-svar, vinster, liveAI-, browser-, mobil- eller appprestandaprov har körts. [Protokoll och körformat](ab-test.md) är färdiga.
- **Rättigheter:** OVK har endast public_access_only. SKR:s publicerade tillåtelse har ett kommunalt sammanhang. LTU CC BY-SA 4.0 är separat från IFC-Benchs CC BY 4.0 och DigitalHubs MIT.
""")

failed = json.loads((ROOT / "reports/latest-download.json").read_text())["failed"]
write("reports/blocked-and-skipped.md", "# Blockerat, avgränsat och skippat\n\n" +
    f"Nedladdning: {len(rows)}/54 kompletta original, {len(failed)} misslyckade hämtningar. Inget konto/token användes.\n\n" +
    "- Dental Clinic MEP är hämtad men parserblockerad; exakt URL/hash finns i manifestet. Fel och datum finns i validation-summary.json och dental-clinic-mep-parser.log.\n" +
    "- Inga extra projektmodeller, TUM GNI, fantasy-modeller, registreringar eller externa kontakter. Duplex underkataloger med BOQ/produktblad hämtades inte: uppdragets uttryckliga IFC/licens/kort/bild-urval användes.\n" +
    "- Visuell IFC-federation, full geometri/prestanda, OCR, verkliga revisionspar och B-implementation är inte utförda; se data-gaps.md.\n" +
    "- Offline återkörning verifierade hash och skippade samtliga 54 original utan nätåtkomst. Se skip-check.log och download-results.jsonl.\n" +
    "- Appens backend-/frontend-/browsertester kördes inte: ingen appkod ändrades. Dataregressioner och filkontroller redovisas i leveransens README.\n")

write("README.md", f"""
# BIM-data för utveckling och A/B-test

**Hämtat och organiserat: {len(rows)} originalfiler, {summary['bytes']:,} byte ({summary['bytes']/1e9:.3f} GB).** Fyra huvudprojekt med 16 IFC; LTU med 11 objekt-IFC + en egenskapsdefinition; sex svenska PDF och metadata/frågor. 27 av 28 IFC-filer parsas. Dental Clinic MEP är hämtad men parserblockerad. Inga extra projektmodeller hämtades.

Börja med [täckning mot MVP](docs/mvp-coverage.md), [A/B-protokoll](docs/ab-test.md) och [kända luckor](docs/data-gaps.md). De förklarar vad materialet innehåller, varför det behövs, var det ligger och vilka slutsatser det faktiskt stödjer.

{table}

`IfcProduct` inkluderar portar, öppningar och rum; disciplinfiler kan överlappa. Geometriobjekt är objekt med Representation, inte bevisat kompletta triangelnät. Små/stora modellpar stödjer framtida prestandaprov; inga import-/mobilprestandavinster är uppmätta.

## Vad ska öppnas först?

1. [Duplex](docs/datasets/duplex.md): minsta huvudprojekt för import/navigation. Hela projektet hålls utanför promptjustering/träning som vår holdout.
2. [DigitalHub](docs/datasets/digital_hub.md): samläsning av A, värme, rör och ventilation; antal/system och enhetsfel i frågor.
3. [SKR](docs/datasets/se-skr.md): svenska PDF-markeringar, sidkalibrering och mätning. Sju sidor kontrollerade mot utsatta mått. Texten är konturer; OCR krävs för textsökning.
4. [OVK](docs/datasets/se-ovk.md): Ekeröfilens fyra sidor för svensk dokumentchatt; nio egna frågor med fysiska sidreferenser. Malung-Sälens nio sidor är ett OCR-negativprov.
5. [LTU](docs/datasets/se-ltu.md): informationsruta och skick via 10 verifierbara fil→GUID-mappningar; en olöst namnkonflikt.
6. [Dental Clinic](docs/datasets/dental_clinic.md) och [Sixty5](docs/datasets/sixty5.md): fler rum, discipliner och större modeller. Tre Sixty5-filer överskrider appens standardgräns på 100 MB.
7. [IFC-Bench-frågorna](docs/datasets/ifc-bench.md): 329 aktiva frågor, 25 granskningar, separata korrigeringar och två tydligt skilda splitar.

## Struktur och användning

| Sökväg | Innehåll och funktion |
| --- | --- |
| [sources.json](sources.json) | Utgivare, syfte, begränsningar, rättigheter, exakt SHA/version och planerat urval |
| [manifest.csv](manifest.csv) | En rad per nedladdat original: URL, originalnamn, bytes, SHA-256 och skilda statusfält |
| `raw/ifc-bench/{revision}/projects/` | Oförändrade modeller, modellkort, licenser och förhandsbilder |
| `raw/se-skr/2026-10-22/`, `raw/se-ovk/2026-10-22/`, `raw/se-ltu/15829603/` | Separata svenska original; inga påhittade kopplingar till huvudbyggnaderna |
| `processed/ifc/<projekt>/` | inventory.json, filinventarier och objektrader med GUID/psets/typ/placering; separat från appens index |
| `processed/pdf/<källa>/<dokument>/` | Sidregister, textutdrag och renderade PNG; originalen ändras inte |
| [processed/qa](processed/qa) | Aktiv frågefil, granskningar, korrigeringar, LTU-mappning, svenska frågor och A/B-export |
| [reports](reports) | Resultat, fel, hashes, miljö, skalprov och numeriska samordningsunderlag |
| [ATTRIBUTION.md](ATTRIBUTION.md) | Källor och skilda licensvillkor |

Importer i appen är inte utförda här. Använd separat testbyggnad/testinstallation. Importera original-IFC/PDF genom biblioteket; objektraderna är analysunderlag och importeras inte automatiskt till chatten. Lägg aldrig frågor/facit/granskningsfiler i retrieval-indexet. Byggnadsanknytning måste vara belagd. Skapa eventuella egna testärenden som märkta fixturer.

## Återkörning

Från projektroten, Python 3.11.15:

```sh
python3.11 -m venv bim-data/.venv
bim-data/.venv/bin/python -m pip install -r bim-data/requirements-data.txt
bim-data/.venv/bin/python bim-data/scripts/download_data.py
bim-data/.venv/bin/python bim-data/scripts/validate_data.py
bim-data/.venv/bin/python bim-data/scripts/render_pdfs.py
bim-data/.venv/bin/python bim-data/scripts/check_skr_scale.py
bim-data/.venv/bin/python bim-data/scripts/check_length_units.py
bim-data/.venv/bin/python bim-data/scripts/review_data.py
bim-data/.venv/bin/python bim-data/scripts/prepare_ab.py
bim-data/.venv/bin/python bim-data/scripts/build_report.py
```

Validatorn ger **exitkod 1** så länge det kända parserfelet i Dental Clinic MEP kvarstår; läs rapporten och fortsätt följande kommandon separat. Skalkontrollens ändpunkter bygger på visuellt avlästa original i denna låsta version. PDF-sidregistret kopplar in skalrapporten vid nästa validering; separata skalrapporten är alltid källan för kontrollen.

Källregistret skapas före stora hämtningar. Samma körning återanvänder SHA `{revision}`; den följer inte framtida main automatiskt. En ny datasetversion ska få en separat körningsrot med egen kopia av scripts och register; bevara detta kit. Ingen full klon, inga tokens. Vanliga HTTP-filer har högst två försök; Hugging Faces bibliotek hanterar sina transportåterförsök och snapshot-anropet gör högst två försök.

`raw/`, PDF-/IFC-bearbetningar, cache och venv är undantagna från Git. `_snapshot.json` och Hugging Faces `.cache` är genererad körmetadata, inte hämtade original i manifestets antal. OVK-original/fulltext ingår inte i publikt distribuerat datakit.

Snabb kontroll utan nät och utan omhämtning:

```sh
bim-data/.venv/bin/python bim-data/scripts/download_data.py --offline
bim-data/.venv/bin/python -m unittest discover -s bim-data/scripts -p test_data.py -v
```

## Verifierat och kvar

- 54 original finns; storlek, SHA-256, filsignatur och format kontrollerade. Alla IFC-Bench-modeller matchar publicerad LFS-SHA-256; alla 13 LTU-filer matchar publicerad MD5. Andra lokala hashes är inte automatiskt extern källverifiering.
- 27 IFC parsade; ett konkret parserfel. Schema, enheter, klasser, IFC2x3-typinformation, GlobalId, plan, system, placeringar och geometristickprov sparade. Visuell samordning återstår.
- 6 PDF, 20 sidor; 16 utan extraherbar text. Alla sidor renderade; samtliga SKR-sidor och Ekerö sida 2/3 visuellt granskade. SKR:s sju skalprov godkända. OCR har inte körts.
- 329 aktiva IFC-frågor, inga olösta modellfilreferenser. 25 granskade: 13 verifierade, 3 felaktiga, 7 kräver antaganden, 2 återstår. 9 egna svenska dokumentfrågor har sidbelägg.
- Offline återkörning skippade samtliga 54 original efter hashkontroll. Åtta fokuserade scriptregressioner godkända.
- A/B-underlag färdigt för **nuvarande chatt mot förbättrad BIM-sökning**. Variant B är ännu inte implementerad. Inga A/B-resultat, liveAI-anrop, appimporter eller browser-/mobil-/prestandatester har körts.

Detaljer: [kontrollresultat](reports/validation-summary.md), [leveranskontroller](reports/delivery-checks.json), [scriptlogg](reports/script-tests.log), [blockerat/skippat](reports/blocked-and-skipped.md), [miljö](reports/environment.json), [MVP-täckning](docs/mvp-coverage.md). Dataunderlagets färdigställande är inte ett godkännande av appens MVP.
""")
if (ROOT / "reports/workspace-import.json").exists():
    readme_path = ROOT / "README.md"
    current = readme_path.read_text()
    current = current.replace("## Vad ska öppnas först?", "## Nu även i webbläsaren\n\nD-060 har rensat de gamla demobyggnaderna och färdigbearbetat 32 användbara original i den lokala appen. [Börja här i Byggblick](docs/browser-guide.md). Se [aktuell importstatus](reports/workspace-import.md); uppladdat är inte samma sak som färdigkonverterat.\n\n## Vad ska öppnas först?")
    current = current.replace("Importer i appen är inte utförda här.", "Original har nu importerats till den lokala appen. Aktuell status och utvalda browserprov redovisas i [browserguiden](docs/browser-guide.md) och [importrapporten](reports/workspace-import.md).")
    current = current.replace("Inga A/B-resultat, liveAI-anrop, appimporter eller browser-/mobil-/prestandatester har körts.", "Inga A/B-resultat, liveAI-anrop eller mobil-/prestandatester har körts. Appimport och utvalda browserprov tillkom genom D-060 och redovisas separat i browserguiden.")
    readme_path.write_text(current, encoding="utf-8")
    blocked_path = ROOT / "reports/blocked-and-skipped.md"
    blocked_text = blocked_path.read_text().replace("Appens backend-/frontend-/browsertester kördes inte: ingen appkod ändrades. Dataregressioner och filkontroller redovisas i leveransens README.", "D-053:s ursprungliga datasteg körde inga apptester. D-060:s senare demostädning/import ändrade explicit seedning och initialt modellurval; backend-/frontend-/browserresultat redovisas i projektets verifieringsprotokoll och browserguide.")
    blocked_path.write_text(blocked_text, encoding="utf-8")
print(json.dumps({"docs": len(list((ROOT / "docs/datasets").glob("*.md"))), "files": len(rows), "bytes": summary["bytes"]}))
