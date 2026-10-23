# BIM-data för utveckling och A/B-test

## Sammanhörande handlingar för Dental, D-112

Ett separat [researchtillägg](../docs/correlated-test-sources.md) innehåller sju oförändrade Dental-PDF:er: 1 529 987 byte och 42 sidor, med plan-/installationsritningar, utrustningslista och provrapport. [Hämtningsbevis och hashar](research/correlated-sources/dental-clinic/download-evidence.json) hålls skilda från D-053:s manifest. Original ligger under ignorerad `raw/correlated-sources/`. Samma byggnad stöds av utgivarmapp och rumsidentiteter; gemensam revision är inte bevisad. Appimport, full text/OCR-kontroll och [sambandsprov](../docs/cross-document-test-plan.md) återstår.

**D-053:s basleverans: 54 originalfiler, 1,085,792,227 byte (1.086 GB).** Fyra huvudprojekt med 16 IFC; LTU med 11 objekt-IFC + en egenskapsdefinition; sex svenska PDF och metadata/frågor. 27 av 28 IFC-filer parsas. Dental Clinic MEP är hämtad men parserblockerad. Detta är basleveransens historiska status. D-091 kompletterar samma Dental-byggnad med tre källexporter (89 549 321 byte); totalt finns 57 originalfiler/1 175 341 548 byte. Supplementet har eget manifest i [Dental-rapporten](reports/dental-mep-recovery.json) och register i sources.json, utan ändrat A/B-facit.

Börja med [täckning mot MVP](docs/mvp-coverage.md), [A/B-protokoll](docs/ab-test.md) och [kända luckor](docs/data-gaps.md). De förklarar vad materialet innehåller, varför det behövs, var det ligger och vilka slutsatser det faktiskt stödjer.

| Projekt | IFC | Byte IFC | Parsade | IfcProduct | Geometriobjekt |
| --- | ---: | ---: | ---: | ---: | ---: |
| [digital_hub](docs/datasets/digital_hub.md) | 4 | 67,829,367 | 4/4 | 13,677 | 5,152 |
| [sixty5](docs/datasets/sixty5.md) | 7 | 839,866,782 | 7/7 | 188,312 | 78,195 |
| [dental_clinic](docs/datasets/dental_clinic.md) | 3 | 158,364,746 | 2/3 | 4,398 | 4,343 |
| [duplex](docs/datasets/duplex.md) | 2 | 12,785,521 | 2/2 | 1,268 | 1,254 |


`IfcProduct` inkluderar portar, öppningar och rum; disciplinfiler kan överlappa. Geometriobjekt är objekt med Representation, inte bevisat kompletta triangelnät. Små/stora modellpar stödjer framtida prestandaprov; inga import-/mobilprestandavinster är uppmätta.

## Nu även i webbläsaren

D-060 har rensat de gamla demobyggnaderna och färdigbearbetat 32 användbara original i den lokala appen. [Börja här i Byggblick](docs/browser-guide.md). Se [aktuell importstatus](reports/workspace-import.md); uppladdat är inte samma sak som färdigkonverterat.

## Vad ska öppnas först?

1. [Duplex](docs/datasets/duplex.md): minsta huvudprojekt för import/navigation. Hela projektet hålls utanför promptjustering/träning som vår holdout.
2. [DigitalHub](docs/datasets/digital_hub.md): samläsning av A, värme, rör och ventilation; antal/system och enhetsfel i frågor.
3. [SKR](docs/datasets/se-skr.md): svenska PDF-markeringar, sidkalibrering och mätning. Sju sidor kontrollerade mot utsatta mått. Texten är konturer; OCR krävs för textsökning.
4. [OVK](docs/datasets/se-ovk.md): Ekeröfilens fyra sidor för svensk dokumentchatt; nio egna frågor med fysiska sidreferenser. Malung-Sälens nio sidor var tidigare OCR-negativprov; D-090 tillför lokal OCR.
5. [LTU](docs/datasets/se-ltu.md): informationsruta och skick via 10 verifierbara fil→GUID-mappningar; en olöst namnkonflikt.
6. [Dental Clinic](docs/datasets/dental_clinic.md) och [Sixty5](docs/datasets/sixty5.md): fler rum, discipliner och större modeller. Tre Sixty5-filer överskrider appens standardgräns på 100 MB.
7. [IFC-Bench-frågorna](docs/datasets/ifc-bench.md): 329 aktiva frågor, 25 granskningar, separata korrigeringar och två tydligt skilda splitar.

## Struktur och användning

| Sökväg | Innehåll och funktion |
| --- | --- |
| [sources.json](sources.json) | Utgivare, syfte, begränsningar, rättigheter, exakt SHA/version och planerat urval |
| [manifest.csv](manifest.csv) | En rad per nedladdat original: URL, originalnamn, bytes, SHA-256 och skilda statusfält |
| `raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/` | Oförändrade modeller, modellkort, licenser och förhandsbilder |
| `raw/se-skr/2026-10-22/`, `raw/se-ovk/2026-10-22/`, `raw/se-ltu/15829603/` | Separata svenska original; inga påhittade kopplingar till huvudbyggnaderna |
| `processed/ifc/<projekt>/` | inventory.json, filinventarier och objektrader med GUID/psets/typ/placering; separat från appens index |
| `processed/pdf/<källa>/<dokument>/` | Sidregister, textutdrag och renderade PNG; originalen ändras inte |
| [processed/qa](processed/qa) | Aktiv frågefil, granskningar, korrigeringar, LTU-mappning, svenska frågor och A/B-export |
| [reports](reports) | Resultat, fel, hashes, miljö, skalprov och numeriska samordningsunderlag |
| [ATTRIBUTION.md](ATTRIBUTION.md) | Källor och skilda licensvillkor |

Original har nu importerats till den lokala appen. Aktuell status och utvalda browserprov redovisas i [browserguiden](docs/browser-guide.md) och [importrapporten](reports/workspace-import.md). Använd separat testbyggnad/testinstallation. Importera original-IFC/PDF genom biblioteket; objektraderna är analysunderlag och importeras inte automatiskt till chatten. Lägg aldrig frågor/facit/granskningsfiler i retrieval-indexet. Byggnadsanknytning måste vara belagd. Skapa eventuella egna testärenden som märkta fixturer.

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

Källregistret skapas före stora hämtningar. Samma körning återanvänder SHA `9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa`; den följer inte framtida main automatiskt. En ny datasetversion ska få en separat körningsrot med egen kopia av scripts och register; bevara detta kit. Ingen full klon, inga tokens. Vanliga HTTP-filer har högst två försök; Hugging Faces bibliotek hanterar sina transportåterförsök och snapshot-anropet gör högst två försök.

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
- A/B-underlag färdigt för **nuvarande chatt mot förbättrad BIM-sökning**. Variant B är ännu inte implementerad. Inga A/B-resultat, liveAI-anrop eller mobil-/prestandatester har körts. Appimport och utvalda browserprov tillkom genom D-060 och redovisas separat i browserguiden.

Detaljer: [kontrollresultat](reports/validation-summary.md), [leveranskontroller](reports/delivery-checks.json), [scriptlogg](reports/script-tests.log), [blockerat/skippat](reports/blocked-and-skipped.md), [miljö](reports/environment.json), [MVP-täckning](docs/mvp-coverage.md). Dataunderlagets färdigställande är inte ett godkännande av appens MVP.

## Underlagsluckor åtgärdade, D-090–D-092

De fem PDF-filerna har nu 16 OCR-sidor i appen. Dental får tre separata publicerade disciplinexporter; korrupta samlingsfilen förblir bevarad/underkänd. Generell geometrisk analys nås via Granska underlag → Kollisioner och rör i IFC. [Aktuell täckning och gränser](docs/data-gaps.md), [drift-/sökverifiering](reports/data-gaps-workspace.json), [OCR](../docs/ocr.md), [modellanalys](../docs/model-analysis.md). D-053:s manifest och holdout/frågefacit ändras inte av supplementet.
